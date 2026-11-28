"""Redaction pipelines. Each takes one sample and returns predicted entities.

  text       LLM reads the ground-truth text            (upper bound: no vision involved)
  regex      regex baseline on the ground-truth text    (floor)
  vlm        VLM reads the image, returns PII strings   (located later via OCR / oracle words)
  vlm_box    VLM reads the image, returns strings+boxes (end-to-end visual redaction)
  vlm_box_all  same, asked for one box per occurrence   (pages that repeat a value)
  vlm_pdf    VLM receives the scanned PDF as a file     (provider-side PDF handling)
  ocr_llm    OCR -> text -> LLM                         (classic two-stage pipeline)
  ocr_regex  OCR -> text -> regex                       (classic floor)
  gliner     GLiNER-PII + regex on the ground-truth text
  ocr_gliner OCR -> text -> GLiNER-PII + regex          (classic OCR + NER)
  presidio   Presidio Image Redactor: Tesseract -> spaCy/patterns -> its own word boxes
"""
from __future__ import annotations

import base64
from pathlib import Path

from . import prompts
from .baselines import regex_entities
from .llm import Client, image_part, parse_json
from .taxonomy import canon_label

TEXT_PIPELINES = {"text", "regex", "gliner"}
NO_MODEL = {"regex", "ocr_regex", "gliner", "ocr_gliner", "presidio"}   # no LLM, no API key
PIPELINES = TEXT_PIPELINES | {"vlm", "vlm_box", "vlm_box_all", "vlm_pdf", "ocr_llm", "ocr_regex", "ocr_gliner", "presidio"}


def clean_entities(parsed) -> list[dict]:
    items = parsed.get("entities", []) if isinstance(parsed, dict) else parsed if isinstance(parsed, list) else []
    out = []
    for it in items:
        if not isinstance(it, dict) or not str(it.get("text", "")).strip():
            continue
        ent = {"type": canon_label(it.get("type")), "text": str(it["text"]).strip()}
        box = it.get("box")
        if isinstance(box, (list, tuple)) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box):
            ent["box"] = [float(v) for v in box]
        out.append(ent)
    return out


def box_to_pixels(box: list[float], width: int, height: int, fmt: str = "xyxy_1000") -> list[float]:
    """Convert a model-emitted box to pixel [x1, y1, x2, y2]."""
    if fmt == "yxyx_1000":
        box = [box[1], box[0], box[3], box[2]]
    if fmt.endswith("_1000"):
        box = [box[0] * width / 1000, box[1] * height / 1000, box[2] * width / 1000, box[3] * height / 1000]
    x1, x2 = sorted((box[0], box[2]))
    y1, y2 = sorted((box[1], box[3]))
    return [max(0.0, x1), max(0.0, y1), min(float(width), x2), min(float(height), y2)]


def _pdf_part(path: Path) -> dict:
    b64 = base64.b64encode(path.read_bytes()).decode()
    return {"type": "file", "file": {"filename": path.name, "file_data": f"data:application/pdf;base64,{b64}"}}


def predict(sample: dict, sample_dir: Path, pipeline: str, client: Client | None = None,
            model: str | None = None, ocr_cache: Path | None = None) -> dict:
    if pipeline == "regex":
        return {"entities": regex_entities(sample["text"])}
    if pipeline == "gliner":
        from .baselines import gliner_entities
        return {"entities": gliner_entities(sample["text"])}
    if pipeline == "presidio":
        from .baselines import presidio_entities
        return presidio_entities(sample_dir / sample["image"], sample.get("lang", "en"))

    extra: dict = {}
    payload_extra: dict = {}
    if pipeline in ("ocr_llm", "ocr_regex", "ocr_gliner"):
        from .ocr import ocr_words, words_to_text
        words = ocr_words(sample_dir / sample["image"], ocr_cache)
        text = words_to_text(words)
        extra["ocr_text"] = text
        if pipeline == "ocr_regex":
            return {"entities": regex_entities(text), **extra}
        if pipeline == "ocr_gliner":
            from .baselines import gliner_entities
            return {"entities": gliner_entities(text), **extra}
        messages = prompts.text_messages(text)
    elif pipeline == "text":
        messages = prompts.text_messages(sample["text"])
    elif pipeline in ("vlm", "vlm_box", "vlm_box_all"):
        messages = prompts.image_messages(image_part(sample_dir / sample["image"]), with_boxes=(pipeline != "vlm"),
                                          all_occurrences=(pipeline == "vlm_box_all"))
    elif pipeline == "vlm_pdf":
        messages = prompts.image_messages(_pdf_part(sample_dir / sample["pdf"]), with_boxes=False)
        # "native" = the model itself reads the PDF pages; without it OpenRouter would OCR the
        # file first (mistral-ocr) and the arm would silently become an OCR pipeline.
        payload_extra = {"plugins": [{"id": "file-parser", "pdf": {"engine": "native"}}]}
    else:
        raise ValueError(f"unknown pipeline '{pipeline}'")

    reply = client.chat(model, messages, extra=payload_extra)
    parsed = parse_json(reply["text"])
    return {"entities": clean_entities(parsed), "parse_ok": parsed is not None, "raw": reply["text"],
            "usage": reply["usage"], "latency": reply["latency"], "cached": reply["cached"],
            "finish_reason": reply.get("finish_reason"), **extra}
