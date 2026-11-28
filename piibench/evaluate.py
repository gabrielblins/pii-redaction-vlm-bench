"""Score every prediction file in outputs/preds -> outputs/results.{csv,md}.

Image pipelines are scored once per *grounding* (how PII strings become boxes):
  native  boxes emitted by the VLM itself                (vlm_box only)
  oracle  strings matched to ground-truth word boxes     (isolates recognition from localisation)
  ocr     strings matched to OCR word boxes              (what a deployable hybrid system would do)

  python -m piibench.evaluate [--grounding oracle ocr] [--pad 2]
  python -m piibench.evaluate --match bid__ --out outputs/tmp.csv     # score only some files
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from . import metrics
from .grounding import boxes_for, spans_for, text_to_words
from .llm import ROOT, Client
from .pipelines import TEXT_PIPELINES, box_to_pixels
from .run import load_samples


# Share of a gold box that must be covered for the mention to count as redacted: 0.9 where boxes are
# glyph-tight (synthetic set; hyperbots and WebPII after their loaders shrink boxes to the ink).
# BID boxes are hand-drawn around whole lines on photographed cards, hence the looser bar.
FULL_THR = {"bid": 0.75}


def _pad(b, p, w, h):
    return [max(0, b[0] - p), max(0, b[1] - p), min(w, b[2] + p), min(h, b[3] + p)]


def bootstrap_ci(docs: list[dict], n_boot: int = 1000, seed: int = 0) -> dict:
    """95% percentile intervals over documents for detection F1 and fully-redacted rate."""
    import numpy as np
    if len(docs) < 2:
        return {}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(docs), (n_boot, len(docs)))
    det = np.array([[d["det"][k] for k in ("pred_ok", "n_pred", "gold_found", "n_gold")] for d in docs], dtype=float)
    t = det[idx].sum(axis=1)
    prec = np.divide(t[:, 0], t[:, 1], out=np.zeros(n_boot), where=t[:, 1] > 0)
    rec = np.divide(t[:, 2], t[:, 3], out=np.zeros(n_boot), where=t[:, 3] > 0)
    f1 = np.divide(2 * prec * rec, prec + rec, out=np.zeros(n_boot), where=(prec + rec) > 0)
    out = dict(zip(("det_f1_lo", "det_f1_hi"), np.percentile(f1, [2.5, 97.5])))
    out.update(zip(("det_recall_lo", "det_recall_hi"), np.percentile(rec, [2.5, 97.5])))
    has = np.array([d["red"]["mentions"] > 0 for d in docs], dtype=float)
    full = np.array([d["red"]["mentions"] > 0 and d["red"]["mentions_redacted"] == d["red"]["mentions"] for d in docs], dtype=float)
    if has.sum():
        rate = np.divide(full[idx].sum(axis=1), has[idx].sum(axis=1), out=np.zeros(n_boot), where=has[idx].sum(axis=1) > 0)
        out.update(zip(("full_lo", "full_hi"), np.percentile(rate, [2.5, 97.5])))
    return {k: float(v) for k, v in out.items()}


def _cost(usage: dict, model_cfg: dict) -> float:
    """Billed cost if the provider reported one, else list price x tokens (free-quota runs)."""
    if usage.get("cost"):
        return usage["cost"]
    price = model_cfg.get("price")
    if not price:
        return 0.0
    return (usage.get("prompt_tokens", 0) * price[0] + usage.get("completion_tokens", 0) * price[1]) / 1e6


def score_file(path: Path, groundings: list[str], pad: float, cfg: dict) -> list[dict]:
    dataset, variant, pipeline, model = path.stem.split("__")
    samples, sdir = load_samples(dataset, variant)
    by_id = {s["id"]: s for s in samples}
    preds = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    preds = [p for p in preds if p["id"] in by_id]  # a sample can leave a set when its loader is corrected
    base = {"dataset": dataset, "variant": variant if pipeline not in TEXT_PIPELINES else "text",
            "pipeline": pipeline, "model": model, "n": len(preds),
            "parse_fail": sum(p.get("parse_ok") is False for p in preds),
            "cost_usd": round(sum(_cost(p.get("usage") or {}, cfg.get(model, {})) for p in preds), 4),
            "latency_s": round(sum(p.get("latency") or 0 for p in preds) / max(1, len(preds)), 2)}

    has_words = bool(samples and samples[0].get("words"))  # external sets have no word boxes -> no oracle grounding
    groundings = [g for g in groundings if g != "oracle" or has_words]
    if pipeline in TEXT_PIPELINES:
        modes = ["text"]
    elif pipeline == "presidio":
        modes = ["native"]  # Presidio brings its own (Tesseract) boxes
    else:
        modes = (["native"] if pipeline in ("vlm_box", "vlm_box_all") else []) + groundings
    rows = []
    for mode in modes:
        docs = []
        for p in preds:
            s = by_id[p["id"]]
            det = metrics.match_values(s["entities"], p["entities"])
            if mode == "text":
                words = text_to_words(s["text"])
                spans = [sp for e in p["entities"] for sp in spans_for(e["text"], s["text"], words)]
                red = metrics.text_redaction(s["text"], [e["span"] for e in s["entities"]], spans)
            else:
                W, H = s["width"], s["height"]
                if mode == "native":
                    fmt = "xyxy_px" if pipeline == "presidio" else cfg.get(model, {}).get("box_format", "xyxy_1000")
                    boxes = [box_to_pixels(b, W, H, fmt) for e in p["entities"]
                             for b in (e.get("boxes") or ([e["box"]] if "box" in e else []))]
                else:
                    if mode == "oracle":
                        words = s["words"]
                    else:
                        from .ocr import ocr_words
                        words = ocr_words(sdir / s["image"], ROOT / "outputs" / "ocr" / dataset / variant / f"{s['id']}.json")
                    boxes = [b for e in p["entities"] for b in boxes_for(e["text"], words)]
                boxes = [_pad(b, pad, W, H) for b in boxes]
                red = metrics.image_redaction(s["entities"], boxes, s.get("words"), full_thr=FULL_THR.get(dataset, 0.9))
            docs.append({"det": det, "red": red})
        agg = {**metrics.aggregate(docs), **bootstrap_ci(docs)}
        by_label = agg.pop("recall_by_label", {})
        rows.append({**base, "grounding": mode,
                     **{k: round(v, 4) for k, v in agg.items() if k != "n_docs"},
                     **{f"recall_{k}": round(v, 3) for k, v in by_label.items()}})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grounding", nargs="+", default=["oracle"], choices=["oracle", "ocr"])
    ap.add_argument("--pad", type=float, default=2.0, help="pixels added around every predicted box")
    ap.add_argument("--match", default="", help="only score prediction files whose name contains this")
    ap.add_argument("--out", default=str(ROOT / "outputs" / "results.csv"))
    a = ap.parse_args()
    cfg = Client().cfg["models"]
    rows = []
    for path in sorted((ROOT / "outputs" / "preds").glob("*.jsonl")):
        if a.match in path.name:
            rows += score_file(path, a.grounding, a.pad, cfg)
    if not rows:
        print("no predictions found in outputs/preds")
        return
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    show = ["dataset", "variant", "pipeline", "model", "grounding", "n", "det_f1", "det_typed_f1", "det_recall",
            "leak_rate", "over_redaction", "mention_redaction_recall", "doc_fully_redacted", "box_f1", "cost_usd", "latency_s"]
    md = ["| " + " | ".join(show) + " |", "|" + "---|" * len(show)]
    md += ["| " + " | ".join(str(r.get(c, "")) for c in show) + " |" for r in rows]
    Path(a.out).with_suffix(".md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
