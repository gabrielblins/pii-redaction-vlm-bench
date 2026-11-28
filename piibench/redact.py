"""Produce redacted images / side-by-side overlays from a prediction file (for the demo and figures).

  python -m piibench.redact outputs/preds/synth_pt__scan__vlm__gemini-flash.jsonl --n 5 [--grounding oracle|ocr|native]

Writes outputs/redacted/<pred file stem>/<id>.png: left = redacted document,
right = audit view (green = PII correctly covered, red = leaked PII, orange = model box).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

from .grounding import boxes_for
from .llm import ROOT, Client
from .metrics import coverage
from .pipelines import box_to_pixels
from .run import load_samples


def predicted_boxes(pred: dict, sample: dict, sdir: Path, grounding: str, fmt: str, dataset: str, variant: str):
    if grounding == "native":
        return [box_to_pixels(e["box"], sample["width"], sample["height"], fmt) for e in pred["entities"] if "box" in e]
    if grounding == "oracle":
        words = sample["words"]
    else:
        from .ocr import ocr_words
        words = ocr_words(sdir / sample["image"], ROOT / "outputs" / "ocr" / dataset / variant / f"{sample['id']}.json")
    return [b for e in pred["entities"] for b in boxes_for(e["text"], words)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("preds")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--grounding", default="oracle", choices=["oracle", "ocr", "native"])
    ap.add_argument("--pad", type=float, default=2.0)
    a = ap.parse_args()
    path = Path(a.preds)
    dataset, variant, pipeline, model = path.stem.split("__")
    samples, sdir = load_samples(dataset, variant)
    by_id = {s["id"]: s for s in samples}
    fmt = Client().cfg["models"].get(model, {}).get("box_format", "xyxy_1000")
    out = ROOT / "outputs" / "redacted" / path.stem
    out.mkdir(parents=True, exist_ok=True)
    for line in path.read_text(encoding="utf-8").splitlines()[:a.n]:
        pred = json.loads(line)
        s = by_id[pred["id"]]
        boxes = [[b[0] - a.pad, b[1] - a.pad, b[2] + a.pad, b[3] + a.pad]
                 for b in predicted_boxes(pred, s, sdir, a.grounding, fmt, dataset, variant)]
        page = Image.open(sdir / s["image"]).convert("RGB")
        redacted, audit = page.copy(), page.copy()
        d = ImageDraw.Draw(redacted)
        for b in boxes:
            d.rectangle(b, fill=(0, 0, 0))
        d = ImageDraw.Draw(audit, "RGBA")
        for b in boxes:
            d.rectangle(b, outline=(255, 140, 0, 255), width=2)
        for e in s["entities"]:
            for g in e["boxes"]:
                ok = coverage(g, boxes) >= 0.9
                d.rectangle(g, fill=(0, 170, 0, 70) if ok else (230, 0, 0, 90))
        both = Image.new("RGB", (page.width * 2 + 20, page.height), (255, 255, 255))
        both.paste(redacted, (0, 0))
        both.paste(audit, (page.width + 20, 0))
        both.save(out / f"{s['id']}.png")
    print(f"wrote overlays to {out}")


if __name__ == "__main__":
    main()
