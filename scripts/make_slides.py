#!/usr/bin/env python3
"""Build the presentation -> docs/apresentacao.html (one self-contained file, works offline).

  python scripts/make_slides.py

Numbers come from outputs/results.csv, page images and boxes from the processed datasets,
the OCR cache and the prediction files; fonts and the page template live in
scripts/slides_assets/. Nothing is fetched at view time.
"""
from __future__ import annotations

import base64
import csv
import io
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from piibench.llm import Client  # noqa: E402
from piibench.metrics import coverage  # noqa: E402
from piibench.redact import predicted_boxes  # noqa: E402

ASSETS = ROOT / "scripts" / "slides_assets"
CFG = Client().cfg["models"]
ROWS = list(csv.DictReader(open(ROOT / "outputs" / "results.csv", encoding="utf-8")))

# key, display name, group (g = Gemini/Claude, o = OpenAI, a = open weights)
MODELS = [("gemini-pro", "Gemini 4 Hydrogen", "g"), ("claude-sonnet", "Claude Sonnet 5.5", "g"),
          ("gemini-flash", "Gemini 3.8 Flash", "g"), ("claude-haiku", "Claude Haiku 5.5", "g"),
          ("gpt", "GPT-6.1 Sol", "o"), ("gpt-terra", "GPT-5.6 Terra", "o"), ("gpt-luna", "GPT-5.6 Luna", "o"),
          ("qwen-27b", "Qwen 3.8 27B", "a"), ("gemma-31b", "Gemma 4 31B", "a"), ("gemma-26b", "Gemma 4 26B-A4B", "a"),
          ("mistral-small", "Mistral Small", "a"), ("qwen3vl-8b", "Qwen3-VL 8B", "a")]


def val(ds: str, variant: str, pipe: str, model: str, grounding: str, metric: str):
    for r in ROWS:
        if (r["dataset"], r["variant"], r["pipeline"], r["model"], r["grounding"]) == (ds, variant, pipe, model, grounding):
            return float(r[metric]) if r.get(metric) not in ("", None) else None
    return None


def results() -> dict:
    en = "synth_en"
    models = []
    for key, name, group in MODELS:
        n = int(val(en, "clean", "vlm", key, "ocr", "n"))
        models.append({
            "key": key, "name": name, "group": group, "n": n,
            "f1": [val(en, "text", "text", key, "text", "det_f1")] + [val(en, v, "vlm", key, "oracle", "det_f1")
                                                                       for v in ("clean", "scan", "photo", "scan_hard")],
            "full": {"native": val(en, "clean", "vlm_box", key, "native", "doc_fully_redacted"),
                     "hybrid": val(en, "clean", "vlm", key, "ocr", "doc_fully_redacted"),
                     "hybrid_ci": [val(en, "clean", "vlm", key, "ocr", "full_lo"), val(en, "clean", "vlm", key, "ocr", "full_hi")],
                     "ocrllm_scan": val(en, "scan", "ocr_llm", key, "ocr", "doc_fully_redacted"),
                     "hard_hybrid": val(en, "scan_hard", "vlm", key, "ocr", "doc_fully_redacted"),
                     "hard_ocrllm": val(en, "scan_hard", "ocr_llm", key, "ocr", "doc_fully_redacted"),
                     "hard_oracle": val(en, "scan_hard", "vlm", key, "oracle", "doc_fully_redacted")},
            "cost": {"vlm": 1000 * val(en, "clean", "vlm", key, "ocr", "cost_usd") / n,
                     "ocrllm": 1000 * val(en, "scan", "ocr_llm", key, "ocr", "cost_usd") / val(en, "scan", "ocr_llm", key, "ocr", "n")},
            "ext": {ds: {"native": val(ds, "orig", "vlm_box_all", key, "native", "doc_fully_redacted"),
                         "native_orig": val(ds, "orig", "vlm_box", key, "native", "doc_fully_redacted"),
                         "hybrid": val(ds, "orig", "vlm", key, "ocr", "doc_fully_redacted"),
                         "ocrllm": val(ds, "orig", "ocr_llm", key, "ocr", "doc_fully_redacted")} for ds in ("hyperbots", "webpii")},
            "pt_f1_clean": val("synth_pt", "clean", "vlm", key, "oracle", "det_f1"),
        })
    base = {name: {"f1": val(en, "clean", pipe, "none", g, "det_f1"), "full": val(en, "clean", pipe, "none", g, "doc_fully_redacted"),
                   "recall": val(en, "clean", pipe, "none", g, "det_recall"), "precision": val(en, "clean", pipe, "none", g, "det_precision"),
                   "hyperbots": val("hyperbots", "orig", pipe, "none", g, "doc_fully_redacted"),
                   "webpii": val("webpii", "orig", pipe, "none", g, "doc_fully_redacted")}
            for name, pipe, g in (("regex", "ocr_regex", "ocr"), ("gliner", "ocr_gliner", "ocr"), ("presidio", "presidio", "native"))}
    review = json.loads((ROOT / "review" / "data" / "prisma_counts.json").read_text())
    return {"models": models, "baselines": base, "review": review}


# ------------------------------------------------------------------ images and boxes for the interactive slides
def samples(dataset: str, variant: str) -> tuple[dict, Path]:
    d = ROOT / "data" / "processed" / dataset / variant
    with open(d / "samples.jsonl", encoding="utf-8") as f:
        return {(s := json.loads(l))["id"]: s for l in f}, d


def b64(img: Image.Image, quality: int = 80) -> str:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def region(s: dict, left: int = 150, margin: int = 46) -> tuple[int, int, int, int]:
    bs = [g for e in s["entities"] for g in e["boxes"]]
    return (max(0, int(min(b[0] for b in bs)) - left), max(0, int(min(b[1] for b in bs)) - margin),
            min(s["width"], int(max(b[2] for b in bs)) + margin), min(s["height"], int(max(b[3] for b in bs)) + margin))


def system_boxes(dataset, variant, pipeline, model, grounding, doc, pad: float = 2.0) -> list[list[float]]:
    by_id, sdir = samples(dataset, variant)
    f = ROOT / "outputs" / "preds" / f"{dataset}__{variant}__{pipeline}__{model}.jsonl"
    p = next(json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if json.loads(l)["id"] == doc)
    if pipeline == "presidio":
        raw = [b for e in p["entities"] for b in e.get("boxes", [])]
    else:
        raw = predicted_boxes(p, by_id[doc], sdir, grounding, CFG.get(model, {}).get("box_format", "xyxy_1000"), dataset, variant)
    return [[b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad] for b in raw]


def demo_doc(title: str, dataset: str, variant: str, doc: str, systems: list[tuple], width: int = 1000, thr: float = 0.9,
             crop: tuple | None = None) -> dict:
    by_id, sdir = samples(dataset, variant)
    s = by_id[doc]
    x0, y0, x1, y1 = crop or region(s)
    k = width / (x1 - x0)
    img = Image.open(sdir / s["image"]).convert("RGB").crop((x0, y0, x1, y1))
    img = img.resize((width, round((y1 - y0) * k)), Image.LANCZOS)

    def tr(b):
        return [round((b[0] - x0) * k, 1), round((b[1] - y0) * k, 1), round((b[2] - x0) * k, 1), round((b[3] - y0) * k, 1)]

    out_systems = []
    for label, note, pipeline, model, grounding in systems:
        boxes = system_boxes(dataset, variant, pipeline, model, grounding, doc)
        flags = [[coverage(g, boxes) >= thr for g in e["boxes"]] for e in s["entities"]]
        out_systems.append({"label": label, "note": note, "boxes": [tr(b) for b in boxes], "covered": flags})
    return {"title": title, "w": img.width, "h": img.height, "img": b64(img),
            "gold": [{"type": e["type"], "text": e["text"], "boxes": [tr(g) for g in e["boxes"]]} for e in s["entities"]],
            "systems": out_systems}


def demo() -> list[dict]:
    hb = samples("hyperbots", "orig")[0]["pii-0001"]
    return [
        demo_doc("Ficha em inglês, página limpa", "synth_en", "clean", "en_form_0000", [
            ("Presidio", "Tesseract + spaCy, como distribuído", "presidio", "none", "native"),
            ("GLiNER + regex", "OCR → NER, sem LLM", "ocr_gliner", "none", "ocr"),
            ("Claude Haiku: caixas dele", "o modelo lê e desenha", "vlm_box", "claude-haiku", "native"),
            ("Claude Haiku + OCR", "o modelo lê, o OCR localiza", "vlm", "claude-haiku", "ocr"),
            ("GPT-6.1 Sol: caixas dele", "o modelo lê e desenha", "vlm_box", "gpt", "native"),
            ("Gemini 4 + OCR", "o modelo lê, o OCR localiza", "vlm", "gemini-pro", "ocr")]),
        demo_doc("Conversa, scan ruim", "synth_en", "scan_hard", "en_chat_0009", [
            ("GPT-5.6 Terra + OCR", "não consegue ler o scan", "vlm", "gpt-terra", "ocr"),
            ("Gemini 4 + OCR", "lê certo, o OCR não acha", "vlm", "gemini-pro", "ocr"),
            ("OCR → Gemini 4", "só texto do OCR", "ocr_llm", "gemini-pro", "ocr"),
            ("Gemini 4 + caixas verdadeiras", "localização perfeita (referência)", "vlm", "gemini-pro", "oracle")], width=820),
        demo_doc("Formulário KYC (hyperbots)", "hyperbots", "orig", "pii-0001", [
            ("Presidio", "Tesseract + spaCy", "presidio", "none", "native"),
            ("GPT-6.1 Sol: “cada valor uma vez”", "prompt original", "vlm_box", "gpt", "native"),
            ("GPT-6.1 Sol: “cada ocorrência”", "prompt corrigido", "vlm_box_all", "gpt", "native"),
            ("Claude Haiku + OCR", "o modelo lê, o OCR localiza", "vlm", "claude-haiku", "ocr")],
            crop=(40, 130, 1180, int(max(g[3] for e in hb["entities"] for g in e["boxes"])) + 40)),
        demo_doc("Ficha em português", "synth_pt", "clean", "pt_form_0000", [
            ("Presidio", "sem reconhecedor de CPF ou RG", "presidio", "none", "native"),
            ("GLiNER + regex", "OCR → NER, sem LLM", "ocr_gliner", "none", "ocr"),
            ("Gemma 4 31B + OCR", "modelo aberto", "vlm", "gemma-31b", "ocr"),
            ("Gemini 4 + OCR", "o modelo lê, o OCR localiza", "vlm", "gemini-pro", "ocr")]),
    ]


def variants(doc: str = "en_form_0000") -> list[dict]:
    out = []
    for variant, label, desc in (("clean", "Página limpa", "nascida digital"), ("scan", "Scan leve", "±2°, ruído, JPEG q55"),
                                 ("scan_hard", "Scan ruim", "60% da resolução, 3–6°, JPEG q28"), ("photo", "Foto", "perspectiva, fundo, sombra")):
        by_id, sdir = samples("synth_en", variant)
        s = by_id[doc]
        x0, y0, x1, y1 = region(s, left=140, margin=50)
        img = Image.open(sdir / s["image"]).convert("RGB").crop((x0, y0, x1, y1))
        img = img.resize((860, round(img.height * 860 / img.width)), Image.LANCZOS)
        out.append({"label": label, "desc": desc, "img": b64(img, 78), "w": img.width, "h": img.height})
    return out


def before_after(doc: str = "en_letter_0001") -> dict:
    by_id, sdir = samples("synth_en", "scan")
    s = by_id[doc]
    x0, y0, x1, y1 = 40, 60, s["width"] - 60, int(s["height"] * 0.56)
    k = 900 / (x1 - x0)
    img = Image.open(sdir / s["image"]).convert("RGB").crop((x0, y0, x1, y1)).resize((900, round((y1 - y0) * k)), Image.LANCZOS)
    boxes = system_boxes("synth_en", "scan", "ocr_llm", "gemini-pro", "ocr", doc)
    return {"img": b64(img, 80), "w": img.width, "h": img.height,
            "boxes": [[round((b[0] - x0) * k, 1), round((b[1] - y0) * k, 1), round((b[2] - x0) * k, 1), round((b[3] - y0) * k, 1)] for b in boxes]}


def fonts_css() -> str:
    faces = (("Inter", "Inter-latin.woff2", "400 700"), ("Space Grotesk", "SpaceGrotesk-latin.woff2", "400 700"),
             ("JetBrains Mono", "JetBrainsMono-latin.woff2", "400 600"))
    return "\n".join(
        f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{w};font-display:swap;"
        f"src:url(data:font/woff2;base64,{base64.b64encode((ASSETS / f).read_bytes()).decode()}) format('woff2')}}"
        for fam, f, w in faces)


def main() -> None:
    data = {**results(), "demo": demo(), "variants": variants(), "beforeAfter": before_after()}
    html = (ASSETS / "template.html").read_text(encoding="utf-8")
    html = html.replace("/*__FONTS__*/", fonts_css()).replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False))
    out = ROOT / "docs" / "apresentacao.html"
    out.write_text(html, encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
