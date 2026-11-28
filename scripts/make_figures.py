#!/usr/bin/env python3
"""Figures for the README -> docs/figures/*.jpg (data examples and redaction examples).

  python scripts/make_figures.py

Needs the processed datasets, the OCR cache and the prediction files. In the redaction
panels a black box is what the system would hide; a mention is outlined green when at
least 90% of it is covered and filled red when it is left readable.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from piibench.llm import Client  # noqa: E402
from piibench.metrics import coverage  # noqa: E402
from piibench.redact import predicted_boxes  # noqa: E402

OUT = ROOT / "docs" / "figures"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CFG = Client().cfg["models"]
TYPE_COLOURS = {"PERSON": (214, 39, 40), "EMAIL": (31, 119, 180), "PHONE": (44, 160, 44), "ADDRESS": (255, 127, 14),
                "BIRTH_DATE": (148, 103, 189), "GOV_ID": (140, 86, 75), "FINANCIAL": (227, 119, 194),
                "CREDENTIAL": (23, 190, 207), "OTHER_ID": (127, 127, 127)}


def font(size: int, bold: bool = False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def samples(dataset: str, variant: str) -> tuple[dict, Path]:
    d = ROOT / "data" / "processed" / dataset / variant
    with open(d / "samples.jsonl", encoding="utf-8") as f:
        return {(s := json.loads(l))["id"]: s for l in f}, d


def pred(dataset: str, variant: str, pipeline: str, model: str, doc: str) -> dict | None:
    f = ROOT / "outputs" / "preds" / f"{dataset}__{variant}__{pipeline}__{model}.jsonl"
    for line in f.read_text(encoding="utf-8").splitlines():
        p = json.loads(line)
        if p["id"] == doc:
            return p
    return None


def boxes_of(dataset, variant, pipeline, model, grounding, doc, pad: float = 2.0) -> list[list[float]]:
    by_id, sdir = samples(dataset, variant)
    p = pred(dataset, variant, pipeline, model, doc)
    if pipeline == "presidio":
        raw = [b for e in p["entities"] for b in e.get("boxes", [])]
    else:
        raw = predicted_boxes(p, by_id[doc], sdir, grounding, CFG.get(model, {}).get("box_format", "xyxy_1000"), dataset, variant)
    return [[b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad] for b in raw]


def leaked(sample: dict, boxes: list, thr: float = 0.9) -> int:
    return sum(coverage(g, boxes) < thr for e in sample["entities"] for g in e["boxes"])


def audit(dataset: str, variant: str, doc: str, boxes: list | None, thr: float = 0.9) -> Image.Image:
    """Page with predicted boxes blacked out and every gold mention marked covered / leaked."""
    by_id, sdir = samples(dataset, variant)
    s = by_id[doc]
    page = Image.open(sdir / s["image"]).convert("RGB")
    if boxes is None:
        return page
    d = ImageDraw.Draw(page, "RGBA")
    for b in boxes:
        d.rectangle(b, fill=(0, 0, 0, 255))
    for e in s["entities"]:
        for g in e["boxes"]:
            if coverage(g, boxes) >= thr:
                d.rectangle([g[0] - 3, g[1] - 3, g[2] + 3, g[3] + 3], outline=(0, 170, 0, 255), width=3)
            else:
                d.rectangle([g[0] - 3, g[1] - 3, g[2] + 3, g[3] + 3], fill=(230, 0, 0, 70), outline=(230, 0, 0, 255), width=3)
    return page


def pii_region(dataset: str, variant: str, doc: str, margin: int = 40) -> tuple[int, int, int, int]:
    """Crop that holds every PII mention plus the field labels to their left."""
    s = samples(dataset, variant)[0][doc]
    bs = [g for e in s["entities"] for g in e["boxes"]]
    return (max(0, int(min(b[0] for b in bs)) - 230), max(0, int(min(b[1] for b in bs)) - margin),
            min(s["width"], int(max(b[2] for b in bs)) + margin), min(s["height"], int(max(b[3] for b in bs)) + margin))


def fit(crop: tuple[int, int, int, int], n: int, total: int = 1750, gap: int = 16) -> int:
    """Panel height that makes n panels of this crop about `total` pixels wide together."""
    w, h = crop[2] - crop[0], crop[3] - crop[1]
    return round(h * (total - gap * (n + 1)) / n / w)


def montage(panels: list[tuple[str, Image.Image]], height: int, name: str, gap: int = 16, title_size: int = 20,
            quality: int = 82) -> None:
    scaled = [(t, im.resize((max(1, round(im.width * height / im.height)), height), Image.LANCZOS)) for t, im in panels]
    head = title_size * 2 + 14
    width = sum(im.width for _, im in scaled) + gap * (len(scaled) + 1)
    canvas = Image.new("RGB", (width, height + head + gap), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    x = gap
    for title, im in scaled:
        for i, line in enumerate(title.split("\n")[:2]):
            d.text((x, 6 + i * (title_size + 3)), line, fill=(20, 20, 20), font=font(title_size, bold=(i == 0)))
        canvas.paste(im, (x, head))
        d.rectangle([x - 1, head - 1, x + im.width, head + im.height], outline=(170, 170, 170))
        x += im.width + gap
    OUT.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT / name, quality=quality)
    print(f"{name}: {canvas.width}x{canvas.height}, {(OUT / name).stat().st_size // 1024} KB")


# ------------------------------------------------------------------ data examples
def fig_variants(doc: str = "en_form_0000") -> None:
    panels = []
    for variant, title in (("clean", "clean\nborn-digital page"), ("scan", "scan\nlight scan"),
                           ("scan_hard", "scan_hard\nbad scan"), ("photo", "photo\nphone photo")):
        by_id, sdir = samples("synth_en", variant)
        panels.append((title, Image.open(sdir / by_id[doc]["image"]).convert("RGB")))
    montage(panels, 620, "data_variants.jpg")
    # the same lines at native resolution: what "bad scan" means for a reader
    panels = []
    for variant, title in (("clean", "clean"), ("scan", "scan"), ("scan_hard", "scan_hard"), ("photo", "photo")):
        by_id, sdir = samples("synth_en", variant)
        s = by_id[doc]
        im = Image.open(sdir / s["image"]).convert("RGB")
        g = s["entities"][0]["boxes"][0]
        scale = s["width"] / 1240
        w, h = int(520 * scale), int(150 * scale)
        x0, y0 = max(0, int(g[0] - 190 * scale)), max(0, int(g[1] - 50 * scale))
        panels.append((title, im.crop((x0, y0, x0 + w, y0 + h))))
    montage(panels, 170, "data_variants_zoom.jpg", title_size=18)


def fig_doc_types(dataset: str = "synth_en", name: str = "data_doc_types.jpg",
                  titles=("form", "letter", "invoice", "medical", "chat screenshot")) -> None:
    by_id, sdir = samples(dataset, "clean")
    panels = []
    for kind, title in zip(("form", "letter", "invoice", "medical", "chat"), titles):
        s = next(v for v in by_id.values() if v["kind"] == kind)
        panels.append((title, Image.open(sdir / s["image"]).convert("RGB")))
    montage(panels, 560, name)


def fig_gold(doc: str = "en_form_0000", dataset: str = "synth_en", name: str = "data_ground_truth.jpg",
             title: str = "Ground truth: one typed box per PII mention") -> None:
    by_id, sdir = samples(dataset, "clean")
    s = by_id[doc]
    page = Image.open(sdir / s["image"]).convert("RGB")
    d = ImageDraw.Draw(page, "RGBA")
    for e in s["entities"]:
        c = TYPE_COLOURS[e["type"]]
        for g in e["boxes"]:
            d.rectangle([g[0] - 3, g[1] - 3, g[2] + 3, g[3] + 3], fill=c + (50,), outline=c + (255,), width=3)
    bottom = pii_region(dataset, "clean", doc)[3] + 10
    types = list(dict.fromkeys(e["type"] for e in s["entities"]))  # legend, in order of appearance
    f = font(18, bold=True)
    probe = ImageDraw.Draw(page)
    rows, x = [[]], 100
    for t in types:
        w = 40 + int(probe.textlength(t, font=f))
        if x + w > 880 and rows[-1]:
            rows.append([])
            x = 100
        rows[-1].append((x, t))
        x += w + 14
    crop = page.crop((0, 0, 900, bottom + 14 + 34 * len(rows)))
    d = ImageDraw.Draw(crop)
    d.rectangle([0, bottom, crop.width, crop.height], fill=(255, 255, 255))
    for i, row in enumerate(rows):
        for x, t in row:
            y = bottom + 10 + 34 * i
            d.rectangle([x, y + 2, x + 20, y + 22], fill=TYPE_COLOURS[t])
            d.text((x + 28, y), t, fill=(20, 20, 20), font=f)
    montage([(title, crop)], crop.height * 1000 // crop.width, name, title_size=18)


def fig_external() -> None:
    hb, hdir = samples("hyperbots", "orig")
    wp, wdir = samples("webpii", "orig")
    h = next(v for v in hb.values() if v["kind"] == "kyc_form")
    w = next(v for v in wp.values() if v["height"] <= 900 and sum(bool(e["boxes"]) for e in v["entities"]) >= 5)
    him = Image.open(hdir / h["image"]).convert("RGB")
    him = him.crop((0, 0, him.width, int(him.height * 0.62)))
    montage([("hyperbots (CC BY 4.0)\nsynthetic business page, handwriting font", him),
             ("WebPII (Apache-2.0)\ncheckout-page screenshot", Image.open(wdir / w["image"]).convert("RGB"))], 600, "data_external.jpg")


# ------------------------------------------------------------------ redaction examples
def pick(dataset, variant, arms: list[tuple], want: list, docs: list[str] | None = None) -> str:
    """First document whose leaked-mention counts satisfy `want` (one predicate per arm)."""
    by_id, _ = samples(dataset, variant)
    for doc in docs or list(by_id):
        try:
            counts = [leaked(by_id[doc], boxes_of(dataset, variant, *arm, doc)) for arm in arms]
        except Exception:
            continue
        if all(w(c) for w, c in zip(want, counts)):
            return doc
    raise SystemExit(f"no document matches for {arms}")


def fig_who_draws() -> None:
    arms = [("vlm_box", "claude-haiku", "native"), ("vlm", "claude-haiku", "ocr"), ("vlm_box", "gpt", "native")]
    forms = [d for d in samples("synth_en", "clean")[0] if "form" in d or "medical" in d]
    doc = pick("synth_en", "clean", arms, [lambda c: c >= 3, lambda c: c == 0, lambda c: c == 0], forms)
    crop = pii_region("synth_en", "clean", doc)
    titles = ["Claude Haiku draws the boxes\nright values, boxes slightly off: text stays readable",
              "Claude Haiku reads, OCR places the boxes\nsame model, every mention covered",
              "GPT-6.1 Sol draws the boxes\nthe only model whose own boxes are reliable"]
    montage([(t, audit("synth_en", "clean", doc, boxes_of("synth_en", "clean", *arm, doc)).crop(crop)) for t, arm in zip(titles, arms)],
            fit(crop, 3), "redaction_who_draws.jpg", title_size=17)
    print("  who_draws:", doc)


def fig_bad_scan() -> None:
    arms = [("vlm", "gemini-pro", "ocr"), ("ocr_llm", "gemini-pro", "ocr"), ("vlm", "gemini-pro", "oracle")]
    doc = pick("synth_en", "scan_hard", arms, [lambda c: c >= 2, lambda c: c <= 1, lambda c: c == 0])
    crop = pii_region("synth_en", "scan_hard", doc, margin=25)
    titles = ["Gemini reads the image, OCR places boxes\ncorrect strings that the OCR misread get no box",
              "OCR -> Gemini (text only)\nmisread strings still match their own boxes",
              "Gemini reads, true word boxes\nwhat perfect localisation would give"]
    montage([(t, audit("synth_en", "scan_hard", doc, boxes_of("synth_en", "scan_hard", *arm, doc)).crop(crop)) for t, arm in zip(titles, arms)],
            fit(crop, 3), "redaction_bad_scan.jpg", title_size=17)
    print("  bad_scan:", doc)


def fig_baselines(dataset: str = "synth_en", name: str = "redaction_baselines.jpg", titles=None) -> None:
    arms = [("presidio", "none", "native"), ("ocr_gliner", "none", "ocr"), ("vlm", "gemini-pro", "ocr")]
    forms = [d for d in samples(dataset, "clean")[0] if "form" in d]
    doc = pick(dataset, "clean", arms, [lambda c: c >= 3, lambda c: 1 <= c <= 2, lambda c: c == 0], forms)
    crop = pii_region(dataset, "clean", doc)
    titles = titles or ["Presidio (Tesseract + spaCy)\nhides field labels too; address, phone and plate stay",
                        "OCR + GLiNER-PII + regex\nclose, but one miss is enough",
                        "Gemini 4 Hydrogen + OCR boxes\nevery mention covered"]
    montage([(t, audit(dataset, "clean", doc, boxes_of(dataset, "clean", *arm, doc)).crop(crop)) for t, arm in zip(titles, arms)],
            fit(crop, 3), name, title_size=17)
    print("  baselines:", doc)


def fig_portuguese() -> None:
    """The same three kinds of figure for the Portuguese check."""
    fig_doc_types("synth_pt", "data_portuguese.jpg", ("ficha cadastral", "carta", "recibo", "receituário", "conversa"))
    fig_gold("pt_form_0000", "synth_pt", "data_portuguese_ground_truth.jpg", "Referência: uma caixa tipada por menção (CPF e RG são GOV_ID)")
    fig_baselines("synth_pt", "redaction_portuguese.jpg",
                  ["Presidio (Tesseract + spaCy)\nsem reconhecedor de CPF ou RG",
                   "OCR + GLiNER-PII + regex\nquase tudo; uma menção escapa",
                   "Gemini 4 Hydrogen + caixas do OCR\ntodas as menções cobertas"])


def fig_occurrences() -> None:
    arms = [("vlm_box", "gpt", "native"), ("vlm_box_all", "gpt", "native")]
    doc = pick("hyperbots", "orig", arms, [lambda c: c >= 1, lambda c: c == 0])
    s = samples("hyperbots", "orig")[0][doc]
    titles = ['Prompt: "report every distinct value once"\nthe repeated name gets one box; the other stays visible',
              'Prompt: "one box per occurrence"\nsame model, same page']
    top = (0, 0, s["width"], int(max(g[3] for e in s["entities"] for g in e["boxes"])) + 60)
    montage([(t, audit("hyperbots", "orig", doc, boxes_of("hyperbots", "orig", *arm, doc)).crop(top)) for t, arm in zip(titles, arms)],
            fit(top, 2, total=1500), "redaction_occurrences.jpg", title_size=17)
    print("  occurrences:", doc, s["kind"])


def fig_before_after(doc: str = "en_letter_0001") -> None:
    by_id, sdir = samples("synth_en", "scan")
    page = Image.open(sdir / by_id[doc]["image"]).convert("RGB")
    red = page.copy()
    d = ImageDraw.Draw(red)
    for b in boxes_of("synth_en", "scan", "ocr_llm", "gemini-pro", "ocr", doc):
        d.rectangle(b, fill=(0, 0, 0))
    h = int(page.height * 0.6)
    montage([("Input\nlight scan", page.crop((0, 0, page.width, h))),
             ("Output\nOCR -> Gemini 4 Hydrogen, boxes from OCR", red.crop((0, 0, page.width, h)))], 560, "redaction_before_after.jpg")


if __name__ == "__main__":
    which = sys.argv[1:] or ["variants", "doc_types", "gold", "external", "before_after", "who_draws", "bad_scan", "baselines", "occurrences", "portuguese"]
    for name in which:
        globals()[f"fig_{name}"]()
