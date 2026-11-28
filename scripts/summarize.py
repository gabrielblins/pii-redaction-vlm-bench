#!/usr/bin/env python3
"""Pool outputs/results.csv over the two languages -> outputs/summary.md (the tables used in the README).

  python scripts/summarize.py

The main tables are for the English set (synth_en), the focus of the study; Portuguese
(synth_pt) appears only in the comparison table T3.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"gemini-pro": "Gemini 4 Hydrogen", "claude-sonnet": "Claude Sonnet 5.5", "gpt": "GPT-6.1 Sol",
         "gemini-flash": "Gemini 3.8 Flash", "claude-haiku": "Claude Haiku 5.5", "gpt-terra": "GPT-5.6 Terra",
         "gpt-luna": "GPT-5.6 Luna", "qwen-27b": "Qwen 3.8 27B", "gemma-31b": "Gemma 4 31B",
         "gemma-26b": "Gemma 4 26B-A4B", "mistral-small": "Mistral Small 2603", "qwen3vl-8b": "Qwen3-VL 8B",
         "local-qwen3vl-8b": "Qwen3-VL 8B, local (4 bits)", "local-gemma-12b": "Gemma 4 12B, local (4 bits)",
         "none": "Regex (sem modelo)"}
OPEN = {"qwen-27b", "gemma-31b", "gemma-26b", "mistral-small", "qwen3vl-8b"}
SYNTH = ("synth_en",)   # primary analysis: English
API = [m for m in NAMES if m != "none" and not m.startswith("local-")]

rows = list(csv.DictReader(open(ROOT / "outputs" / "results.csv", encoding="utf-8")))


def pool(variant: str, pipeline: str, grounding: str, metric: str, dataset: str | tuple = SYNTH) -> dict[str, tuple[float, int]]:
    datasets = (dataset,) if isinstance(dataset, str) else dataset
    acc = defaultdict(lambda: [0.0, 0])
    for r in rows:
        if (r["variant"], r["pipeline"], r["grounding"]) != (variant, pipeline, grounding) or r[metric] == "":
            continue
        if r["dataset"] not in datasets:
            continue
        acc[r["model"]][0] += float(r[metric]) * int(r["n"])
        acc[r["model"]][1] += int(r["n"])
    return {m: (a / n, n) for m, (a, n) in acc.items()}


def table(title: str, cols: list[tuple[str, dict]], fmt: str = "{:.3f}", models: list[str] | None = None) -> str:
    models = models or API
    out = [f"### {title}", "", "| Modelo | Docs | " + " | ".join(c for c, _ in cols) + " |", "|---|---|" + "---|" * len(cols)]
    for m in models:
        if not any(m in d for _, d in cols):
            continue
        n = max(d[m][1] for _, d in cols if m in d)
        cells = [fmt.format(d[m][0]) if m in d else "–" for _, d in cols]
        out.append(f"| {NAMES[m]}{' (aberto)' if m in OPEN else ''} | {n} | " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"



parts = []
parts.append(table("T1. Detecção: F1 por valor", [
    ("Texto", pool("text", "text", "text", "det_f1")),
    ("Imagem limpa", pool("clean", "vlm", "oracle", "det_f1")),
    ("Scan leve", pool("scan", "vlm", "oracle", "det_f1")),
    ("Foto", pool("photo", "vlm", "oracle", "det_f1")),
    ("Scan ruim", pool("scan_hard", "vlm", "oracle", "det_f1")),
    ("OCR→LLM, scan leve", pool("scan", "ocr_llm", "oracle", "det_f1")),
    ("OCR→LLM, scan ruim", pool("scan_hard", "ocr_llm", "oracle", "det_f1"))]))
for metric, name, fmt in (("doc_fully_redacted", "documentos totalmente redigidos", "{:.0%}"),
                          ("leak_rate", "área de PII vazada", "{:.1%}"),
                          ("over_redaction", "palavras não sensíveis cobertas", "{:.1%}")):
    parts.append(table(f"T2. Redação: {name}", [
        ("Limpa: caixas do VLM", pool("clean", "vlm_box", "native", metric)),
        ("Limpa: VLM + caixas do OCR", pool("clean", "vlm", "ocr", metric)),
        ("Limpa: VLM + caixas verdadeiras", pool("clean", "vlm", "oracle", metric)),
        ("Scan leve: caixas do VLM", pool("scan", "vlm_box", "native", metric)),
        ("Scan leve: VLM + caixas do OCR", pool("scan", "vlm", "ocr", metric)),
        ("Scan leve: OCR→LLM", pool("scan", "ocr_llm", "ocr", metric)),
        ("Foto: VLM + caixas do OCR", pool("photo", "vlm", "ocr", metric)),
        ("Scan ruim: VLM + caixas do OCR", pool("scan_hard", "vlm", "ocr", metric)),
        ("Scan ruim: OCR→LLM", pool("scan_hard", "ocr_llm", "ocr", metric)),
        ("Scan ruim: VLM + caixas verdadeiras", pool("scan_hard", "vlm", "oracle", metric))], fmt))
parts.append(table("T3. Verificação em português: mesmo desenho, documentos pt-BR", [
    (f"{name}, {lang}", pool(v, p, g, metric, f"synth_{lang}"))
    for name, v, p, g, metric in (("F1 texto", "text", "text", "text", "det_f1"),
                                  ("F1 imagem limpa", "clean", "vlm", "oracle", "det_f1"),
                                  ("F1 scan ruim", "scan_hard", "vlm", "oracle", "det_f1"),
                                  ("Totalmente redigidos (limpa, caixas do OCR)", "clean", "vlm", "ocr", "doc_fully_redacted"))
    for lang in ("en", "pt")], models=[m for m in NAMES if m != "none"]))
labels = ["PERSON", "EMAIL", "PHONE", "ADDRESS", "BIRTH_DATE", "GOV_ID", "FINANCIAL", "CREDENTIAL", "OTHER_ID"]
parts.append(table("T4. Recall por rótulo, imagem limpa", [(l, pool("clean", "vlm", "oracle", f"recall_{l}")) for l in labels], "{:.2f}"))
parts.append(table("T5. Recall por rótulo, scan ruim", [(l, pool("scan_hard", "vlm", "oracle", f"recall_{l}")) for l in labels], "{:.2f}"))

cost, lat = pool("clean", "vlm", "oracle", "cost_usd"), pool("clean", "vlm", "oracle", "latency_s")
out = ["### T6. Custo e latência por documento (imagem limpa, `vlm`)", "", "| Modelo | USD por 1.000 documentos | Latência média (s) |", "|---|---|---|"]
for m in NAMES:
    if m in cost:
        n = cost[m][1]
        usd = sum(float(r["cost_usd"]) for r in rows if (r["variant"], r["pipeline"], r["grounding"], r["model"]) == ("clean", "vlm", "oracle", m)
                  and r["dataset"] in SYNTH) / n
        note = " (preço de tabela; rodou na cota gratuita)" if m.startswith("gpt") else ""
        out.append(f"| {NAMES[m]} | {'local' if usd == 0 else f'{1000 * usd:.2f}{note}'} | {lat[m][0]:.1f} |")
parts.append("\n".join(out) + "\n")

# ---- baselines without an LLM, on the synthetic set
def one(variant, pipeline, grounding, metric, dataset=SYNTH):
    d = pool(variant, pipeline, grounding, metric, dataset)
    return d["none"][0] if "none" in d else None


def cell(v, fmt):
    return "–" if v is None else fmt.format(v)


BASE_ROWS = [("Regex", "regex", "ocr_regex"), ("GLiNER-PII + regex", "gliner", "ocr_gliner"), ("Presidio (Tesseract + spaCy)", None, "presidio")]
out = ["### T8. Baselines sem LLM no conjunto sintético", "",
       "| Sistema | Entrada | F1 | Precisão | Recall | Área de PII vazada | Palavras não sensíveis cobertas | Documentos totalmente redigidos |", "|---|---|---|---|---|---|---|---|"]
for name, text_pipe, img_pipe in BASE_ROWS:
    arms = ([("Texto", "text", text_pipe, "text")] if text_pipe else []) + [
        (label, v, img_pipe, "native" if img_pipe == "presidio" else "ocr")
        for label, v in (("Imagem limpa", "clean"), ("Scan leve", "scan"), ("Foto", "photo"), ("Scan ruim", "scan_hard"))]
    for label, v, pipe, g in arms:
        vals = [one(v, pipe, g, m) for m in ("det_f1", "det_precision", "det_recall", "leak_rate", "over_redaction", "doc_fully_redacted")]
        if vals[0] is not None:
            out.append(f"| {name} | {label} | " + " | ".join(cell(x, f) for x, f in zip(vals, ["{:.3f}"] * 3 + ["{:.1%}"] * 2 + ["{:.0%}"])) + " |")
parts.append("\n".join(out) + "\n")

# ---- local models next to their API counterparts
LOCAL = ["local-qwen3vl-8b", "qwen3vl-8b"]
parts.append(table("T9. Modelos locais (RTX 4060 Ti 16 GB, Ollama) × API: F1 de detecção", [
    ("Texto", pool("text", "text", "text", "det_f1")),
    ("Imagem limpa", pool("clean", "vlm", "oracle", "det_f1")),
    ("Scan leve", pool("scan", "vlm", "oracle", "det_f1")),
    ("Foto", pool("photo", "vlm", "oracle", "det_f1")),
    ("Scan ruim", pool("scan_hard", "vlm", "oracle", "det_f1")),
    ("OCR→LLM, scan ruim", pool("scan_hard", "ocr_llm", "oracle", "det_f1"))], models=LOCAL))
parts.append(table("T9b. Modelos locais × API: documentos totalmente redigidos e latência", [
    ("Limpa: caixas do VLM", pool("clean", "vlm_box", "native", "doc_fully_redacted")),
    ("Limpa: VLM + caixas do OCR", pool("clean", "vlm", "ocr", "doc_fully_redacted")),
    ("Scan leve: OCR→LLM", pool("scan", "ocr_llm", "ocr", "doc_fully_redacted")),
    ("Scan ruim: VLM + caixas do OCR", pool("scan_hard", "vlm", "ocr", "doc_fully_redacted")),
    ("Scan ruim: OCR→LLM", pool("scan_hard", "ocr_llm", "ocr", "doc_fully_redacted")),
    ("Latência, imagem (s)", pool("clean", "vlm", "oracle", "latency_s")),
    ("Latência, texto (s)", pool("text", "text", "text", "latency_s"))], "{:.2f}", models=LOCAL))

# ---- external datasets
EXT = (("bid", "BID: documentos de identidade brasileiros (RG, CPF, CNH), 120 imagens"),
       ("hyperbots", "hyperbots: documentos empresariais sintéticos em inglês, 100 páginas"),
       ("webpii", "WebPII: capturas de tela de páginas de compra, 100 imagens"))
for ds, title in EXT:
    # pages of the English external sets repeat values, so their box arm is the "one box per occurrence" one
    box_arm = "vlm_box_all" if pool("orig", "vlm_box_all", "native", "leak_rate", ds) else "vlm_box"
    cols = [("Recall (VLM lê a imagem)", pool("orig", "vlm", "ocr", "det_recall", ds)),
            ("Precisão", pool("orig", "vlm", "ocr", "det_precision", ds)),
            ("Recall (OCR→LLM)", pool("orig", "ocr_llm", "ocr", "det_recall", ds)),
            ("Totalmente redigidos: caixas do VLM", pool("orig", box_arm, "native", "doc_fully_redacted", ds)),
            ("Totalmente redigidos: VLM + caixas do OCR", pool("orig", "vlm", "ocr", "doc_fully_redacted", ds)),
            ("Totalmente redigidos: OCR→LLM", pool("orig", "ocr_llm", "ocr", "doc_fully_redacted", ds)),
            ("Área vazada: caixas do VLM", pool("orig", box_arm, "native", "leak_rate", ds)),
            ("Área vazada: VLM + caixas do OCR", pool("orig", "vlm", "ocr", "leak_rate", ds))]
    t = table(f"T10. {title}", cols, "{:.2f}", models=[m for m in NAMES if m != "none"])
    extra = []
    for name, _, pipe in BASE_ROWS:
        g = "native" if pipe == "presidio" else "ocr"
        r, pr, full, leak = (one("orig", pipe, g, m, ds) for m in ("det_recall", "det_precision", "doc_fully_redacted", "leak_rate"))
        if r is not None:
            own = (cell(full, "{:.2f}"), "–", "–") if pipe == "presidio" else ("–", "–", cell(full, "{:.2f}"))
            n = [int(x["n"]) for x in rows if (x["dataset"], x["pipeline"], x["grounding"]) == (ds, pipe, g)][0]
            extra.append(f"| {name} | {n} | {'–' if pipe != 'presidio' else cell(r, '{:.2f}')} | {cell(pr, '{:.2f}')} | "
                         f"{'–' if pipe == 'presidio' else cell(r, '{:.2f}')} | {own[0]} | {own[1]} | {own[2]} | "
                         f"{cell(leak, '{:.2f}') if pipe == 'presidio' else '–'} | {'–' if pipe == 'presidio' else cell(leak, '{:.2f}')} |")
    parts.append(t + "\n".join(extra) + "\n")


# ---- effect of asking for one box per occurrence (external English sets)
for ds in ("hyperbots", "webpii"):
    parts.append(table(f"T10b. {ds}: caixas do VLM, 'cada valor uma vez' × 'cada ocorrência' (documentos totalmente redigidos)", [
        ("Prompt original", pool("orig", "vlm_box", "native", "doc_fully_redacted", ds)),
        ("Uma caixa por ocorrência", pool("orig", "vlm_box_all", "native", "doc_fully_redacted", ds)),
        ("VLM + caixas do OCR", pool("orig", "vlm", "ocr", "doc_fully_redacted", ds))], "{:.2f}"))

# ---- 95% bootstrap intervals for the headline numbers (English set)
def ci(variant, pipeline, grounding, lo, hi, fmt):
    out = {}
    for r in rows:
        if (r["dataset"], r["variant"], r["pipeline"], r["grounding"]) == ("synth_en", variant, pipeline, grounding) and r.get(lo):
            out[r["model"]] = f"{fmt.format(float(r[lo]))}–{fmt.format(float(r[hi]))}"
    return out


CI_COLS = [("F1 imagem limpa", ci("clean", "vlm", "oracle", "det_f1_lo", "det_f1_hi", "{:.3f}")),
           ("F1 scan ruim", ci("scan_hard", "vlm", "oracle", "det_f1_lo", "det_f1_hi", "{:.3f}")),
           ("Totalmente redigidos, limpa: caixas do VLM", ci("clean", "vlm_box", "native", "full_lo", "full_hi", "{:.0%}")),
           ("Totalmente redigidos, limpa: VLM + OCR", ci("clean", "vlm", "ocr", "full_lo", "full_hi", "{:.0%}")),
           ("Totalmente redigidos, scan ruim: OCR→LLM", ci("scan_hard", "ocr_llm", "ocr", "full_lo", "full_hi", "{:.0%}"))]
out = ["### T11. Intervalos de 95% (bootstrap sobre documentos), conjunto em inglês", "",
       "| Modelo | " + " | ".join(c for c, _ in CI_COLS) + " |", "|---|" + "---|" * len(CI_COLS)]
for m in NAMES:
    if any(m in d for _, d in CI_COLS):
        out.append(f"| {NAMES[m]} | " + " | ".join(d.get(m, "–") for _, d in CI_COLS) + " |")
parts.append("\n".join(out) + "\n")

(ROOT / "outputs" / "summary.md").write_text("\n".join(parts), encoding="utf-8")
print("\n".join(parts))
