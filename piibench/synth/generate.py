"""Render the synthetic documents into paired modalities with exact PII boxes.

For every document we write the *same content* as:
  text       plain text + character spans
  clean      born-digital page image (PNG)
  scan       mild flatbed-scan simulation (grayscale, skew, blur, noise, JPEG) + 1-page PDF
  scan_hard  low-DPI, strongly skewed, noisy, heavily compressed scan + 1-page PDF
  photo      phone photo: perspective, background, colour cast, shadow

so any accuracy difference between arms is caused by the modality, not the content.

Usage:  python -m piibench.synth.generate --lang pt --n 100
Output: data/processed/synth_<lang>/<variant>/{samples.jsonl, images/, pdf/}
"""
from __future__ import annotations

import argparse
import io
import json
import random
import re
from pathlib import Path

import numpy as np
from faker import Faker
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..grounding import merge_line_boxes
from .markup import parse
from .templates import TEMPLATES, Persona

ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = Path("/usr/share/fonts/truetype")
FONTS = {  # family -> (regular, bold)
    "sans": ("dejavu/DejaVuSans.ttf", "dejavu/DejaVuSans-Bold.ttf"),
    "serif": ("dejavu/DejaVuSerif.ttf", "dejavu/DejaVuSerif-Bold.ttf"),
    "ubuntu": ("ubuntu/Ubuntu-R.ttf", "ubuntu/Ubuntu-B.ttf"),
}
MONO = "dejavu/DejaVuSansMono.ttf"


# --------------------------------------------------------------- rendering
def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / path), size)


def _wrap(line: str, offset: int, font, max_w: float, keep_spaces: bool):
    """Greedy wrap -> visual lines of (text, global_start, x_offset)."""
    space = font.getlength(" ")
    rows, row, x = [], [], 0.0
    for m in re.finditer(r"\S+", line):
        w = font.getlength(m.group())
        if keep_spaces:  # monospace tables: honour the original column positions
            x = font.getlength(line[:m.start()])
        elif row and x + w > max_w:
            rows.append(row)
            row, x = [], 0.0
        row.append((m.group(), offset + m.start(), x))
        x += w + space
    if row:
        rows.append(row)
    return rows


def render(parsed, rng: random.Random, chat: bool) -> tuple[Image.Image, list[dict]]:
    family = rng.choice(list(FONTS))
    size = rng.randint(21, 26) if not chat else rng.randint(26, 30)
    W = 1240 if not chat else 900
    margin = rng.randint(70, 110) if not chat else 36
    fonts = {"body": _font(FONTS[family][0], size), "h1": _font(FONTS[family][1], int(size * 1.5)),
             "h2": _font(FONTS[family][1], int(size * 1.1)), "mono": _font(MONO, size - 2),
             "left": _font(FONTS["sans"][0], size), "right": _font(FONTS["sans"][0], size)}
    bg = (255, 255, 255) if not chat else (236, 229, 221)
    ink = (rng.randint(0, 40),) * 3
    H = 4000
    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)
    words: list[dict] = []
    y = margin
    if chat:  # header bar behind the contact name
        draw.rectangle([0, 0, W, margin + int(size * 3.4)], fill=(7, 94, 84))

    for style, line, offset in parsed:
        font = fonts[style]
        lh = int(font.size * rng.uniform(1.42, 1.5))
        if not line.strip():
            y += int(lh * 0.6)
            continue
        bubble = style in ("left", "right")
        max_w = (W - 2 * margin) * (0.72 if bubble else 1.0)
        rows = _wrap(line, offset, font, max_w, keep_spaces=(style == "mono"))
        colour = ink
        x0 = margin
        if bubble:
            pad = 16
            bw = max(r[-1][2] + font.getlength(r[-1][0]) for r in rows) + 2 * pad
            bh = lh * len(rows) + 2 * pad - (lh - font.size) // 2
            x0 = margin if style == "left" else W - margin - bw
            draw.rounded_rectangle([x0, y, x0 + bw, y + bh], radius=14,
                                   fill=(255, 255, 255) if style == "left" else (220, 248, 198))
            x0, y = x0 + pad, y + pad
        elif chat:
            colour = (255, 255, 255)  # header text on the dark bar
        for row in rows:
            for text, start, dx in row:
                draw.text((x0 + dx, y), text, font=font, fill=colour)
                l, t, r, b = font.getbbox(text)
                words.append({"text": text, "span": [start, start + len(text)],
                              "box": [x0 + dx + l, y + t, x0 + dx + r, y + b]})
            y += lh
        if bubble:
            y += 16 + 10
    height = max(y + margin, 1754 if not chat else 1600)
    return img.crop((0, 0, W, min(height, H))), words


# ------------------------------------------------------------ degradations
def _homography(src, dst) -> np.ndarray:
    A, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    h = np.linalg.solve(np.array(A, float), np.array(b, float))
    return np.append(h, 1.0).reshape(3, 3)


def _warp(img: Image.Image, Hm: np.ndarray, size, fill) -> Image.Image:
    inv = np.linalg.inv(Hm)
    inv /= inv[2, 2]
    return img.transform(size, Image.Transform.PERSPECTIVE, tuple(inv.flatten()[:8]),
                         Image.Resampling.BICUBIC, fillcolor=fill)


def _warp_box(box, Hm: np.ndarray) -> list[float]:
    x1, y1, x2, y2 = box
    pts = np.array([[x1, y1, 1], [x2, y1, 1], [x2, y2, 1], [x1, y2, 1]], float) @ Hm.T
    pts = pts[:, :2] / pts[:, 2:3]
    return [float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max())]


def _rot_scale(w, h, deg, scale) -> tuple[np.ndarray, tuple[int, int]]:
    """Rotate about the page centre, then scale; output canvas is (w*scale, h*scale)."""
    t = np.deg2rad(deg)
    c, s = np.cos(t), np.sin(t)
    T1 = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1]], float)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)
    S = np.diag([scale, scale, 1.0])
    T2 = np.array([[1, 0, w * scale / 2], [0, 1, h * scale / 2], [0, 0, 1]], float)
    return T2 @ S @ R @ T1, (int(w * scale), int(h * scale))


def _noise(img: Image.Image, nprng, sigma: float, gradient: float, speckle: float = 0.0) -> Image.Image:
    a = np.asarray(img).astype(np.float32)
    h, w = a.shape[:2]
    if gradient:  # uneven illumination across the page
        gx = np.linspace(-1, 1, w)[None, :] * nprng.uniform(-1, 1)
        gy = np.linspace(-1, 1, h)[:, None] * nprng.uniform(-1, 1)
        g = (1 - gradient * (gx + gy + 1) / 2)
        a *= g[..., None] if a.ndim == 3 else g
    a += nprng.normal(0, sigma, a.shape)
    if speckle:
        mask = nprng.random((h, w)) < speckle
        a[mask] = nprng.choice([0, 255], size=int(mask.sum()))[:, None] if a.ndim == 3 else nprng.choice([0, 255], size=int(mask.sum()))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _jpeg(img: Image.Image, q: int) -> Image.Image:
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=q)
    buf.seek(0)
    return Image.open(buf).copy()


def degrade(img: Image.Image, variant: str, rng: random.Random, nprng) -> tuple[Image.Image, np.ndarray]:
    w, h = img.size
    if variant == "clean":
        return img, np.eye(3)
    if variant == "scan":
        Hm, size = _rot_scale(w, h, rng.uniform(-2, 2), 1.0)
        out = _warp(img, Hm, size, (255, 255, 255)).convert("L").filter(ImageFilter.GaussianBlur(0.7))
        return _jpeg(_noise(out, nprng, 9, 0.10), 55), Hm
    if variant == "scan_hard":
        Hm, size = _rot_scale(w, h, rng.choice([-1, 1]) * rng.uniform(3, 6), 0.6)
        out = _warp(img, Hm, size, (255, 255, 255)).convert("L").filter(ImageFilter.GaussianBlur(1.0))
        return _jpeg(_noise(out, nprng, 20, 0.30, speckle=0.004), 28), Hm
    if variant == "photo":
        cw, ch = int(w * 1.12), int(h * 1.12)
        j = lambda f: rng.uniform(0, f)  # noqa: E731
        dst = [(cw * (0.04 + j(0.07)), ch * (0.04 + j(0.06))), (cw * (0.96 - j(0.07)), ch * (0.04 + j(0.06))),
               (cw * (0.98 - j(0.03)), ch * (0.97 - j(0.03))), (cw * (0.02 + j(0.03)), ch * (0.97 - j(0.03)))]
        Hm = _homography([(0, 0), (w, 0), (w, h), (0, h)], dst)
        desk = tuple(rng.randint(60, 130) for _ in range(3))
        out = _warp(img, Hm, (cw, ch), desk).filter(ImageFilter.GaussianBlur(0.8))
        a = np.asarray(out).astype(np.float32) * np.array([1.0, 0.97, 0.90])  # warm cast
        return _jpeg(_noise(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), nprng, 6, 0.35), 70), Hm
    raise ValueError(variant)


VARIANTS = ["clean", "scan", "scan_hard", "photo"]


# --------------------------------------------------------------------- main
def build(lang: str, n: int, seed: int, out_root: Path) -> None:
    rng = random.Random(seed)
    nprng = np.random.default_rng(seed)
    fk = Faker("pt_BR" if lang == "pt" else "en_US")
    fk.seed_instance(seed)
    base = out_root / f"synth_{lang}"
    files = {}
    for v in VARIANTS:
        (base / v / "images").mkdir(parents=True, exist_ok=True)
        files[v] = open(base / v / "samples.jsonl", "w", encoding="utf-8")
    kinds = list(TEMPLATES[lang])
    for i in range(n):
        kind = kinds[i % len(kinds)]
        persona = Persona(lang, rng, fk)
        parsed, text, entities = parse(TEMPLATES[lang][kind](persona, rng))
        page, words = render(parsed, rng, chat=(kind == "chat"))
        for w in words:
            w["pii"] = any(w["span"][0] < e["span"][1] and e["span"][0] < w["span"][1] for e in entities)
        sid = f"{lang}_{kind}_{i:04d}"
        for v in VARIANTS:
            img, Hm = degrade(page, v, rng, nprng)
            ext = "png" if v == "clean" else "jpg"
            img.save(base / v / "images" / f"{sid}.{ext}", **({} if ext == "png" else {"quality": 92}))
            vwords = [{**w, "box": [round(c, 1) for c in _warp_box(w["box"], Hm)]} for w in words]
            vents = []
            for e in entities:
                boxes = [w["box"] for w in vwords if w["span"][0] < e["span"][1] and e["span"][0] < w["span"][1]]
                vents.append({**e, "boxes": merge_line_boxes(boxes)})
            rec = {"id": sid, "lang": lang, "kind": kind, "text": text, "image": f"images/{sid}.{ext}",
                   "width": img.width, "height": img.height, "entities": vents, "words": vwords}
            if v.startswith("scan"):
                (base / v / "pdf").mkdir(exist_ok=True)
                img.convert("RGB").save(base / v / "pdf" / f"{sid}.pdf", "PDF", resolution=150.0)
                rec["pdf"] = f"pdf/{sid}.pdf"
            files[v].write(json.dumps(rec, ensure_ascii=False) + "\n")
    for f in files.values():
        f.close()
    print(f"wrote {n} docs x {len(VARIANTS)} variants -> {base}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["pt", "en"], default="pt")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=str(ROOT / "data" / "processed"))
    a = ap.parse_args()
    build(a.lang, a.n, a.seed, Path(a.out))
