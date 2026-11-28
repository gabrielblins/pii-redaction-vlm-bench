"""Baselines without an LLM.

  regex     regular expressions for structured PII. Cannot find names or addresses by design:
            it shows how much of the task is pattern matching.
  GLiNER    zero-shot NER (urchade/gliner_multi_pii-v1), united with the regex patterns.
  Presidio  Microsoft Presidio Image Redactor as shipped: Tesseract OCR + spaCy NER + its own
            pattern recognizers (none of them Brazilian), boxes from Tesseract words.
"""
from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path

_PATTERNS = [
    ("EMAIL", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    ("GOV_ID", r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),                    # CPF (formatted)
    ("GOV_ID", r"\b\d{2}\.\d{3}\.\d{3}-[\dXx]\b"),                    # RG
    ("GOV_ID", r"\b\d{3}-\d{2}-\d{4}\b"),                             # SSN
    ("FINANCIAL", r"\b(?:\d{4}[ -]){3}\d{4}\b"),                      # card number
    ("PHONE", r"(?:\+55\s?)?\(?\b\d{2}\)?\s?9\d{4}-\d{4}\b"),         # BR mobile
    ("PHONE", r"(?:\+1\s?)?\(?\b\d{3}\)?[ -]\d{3}-\d{4}\b"),          # US phone
    ("ADDRESS", r"\b\d{5}-\d{3}\b"),                                  # CEP
    ("OTHER_ID", r"\b[A-Z]{3}\d[A-Z]\d{2}\b"),                        # Mercosul plate
    ("OTHER_ID", r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),                     # IPv4
]
_BIRTH = re.compile(r"(?:nasc\w*|birth|DOB|born)\D{0,25}(\d{2}/\d{2}/\d{4})", re.I)
_NOT_PERSONAL = re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b|\b(?:0800|1-800)[ -]\d{3}[ -]\d{4}\b")


def regex_entities(text: str) -> list[dict]:
    blocked = [m.span() for m in _NOT_PERSONAL.finditer(text)]
    out, taken = [], []
    for label, pat in _PATTERNS:
        for m in re.finditer(pat, text):
            s, e = m.span()
            if any(s < be and bs < e for bs, be in blocked + taken):
                continue
            taken.append((s, e))
            out.append({"type": label, "text": m.group()})
    out += [{"type": "BIRTH_DATE", "text": m.group(1)} for m in _BIRTH.finditer(text)]
    return out


# ------------------------------------------------------------------ GLiNER (zero-shot NER)
GLINER_MODEL = "urchade/gliner_multi_pii-v1"
GLINER_LABELS = {
    "person": "PERSON", "email": "EMAIL", "phone number": "PHONE", "address": "ADDRESS", "postal code": "ADDRESS",
    "date of birth": "BIRTH_DATE", "cpf": "GOV_ID", "social security number": "GOV_ID",
    "identity card number": "GOV_ID", "national id number": "GOV_ID", "driver's license number": "GOV_ID",
    "passport number": "GOV_ID", "credit card number": "FINANCIAL", "bank account number": "FINANCIAL",
    "iban": "FINANCIAL", "username": "CREDENTIAL", "password": "CREDENTIAL",
    "license plate number": "OTHER_ID", "ip address": "OTHER_ID", "medical record number": "OTHER_ID",
}


@lru_cache(maxsize=1)
def _gliner():
    import torch
    from gliner import GLiNER
    model = GLiNER.from_pretrained(GLINER_MODEL)
    return model.to("cuda") if torch.cuda.is_available() else model


def _chunks(text: str, max_words: int = 120) -> list[str]:
    """Groups of whole lines, small enough for the model's 384-token window."""
    out, cur, n = [], [], 0
    for line in text.split("\n"):
        k = len(line.split())
        if cur and n + k > max_words:
            out.append("\n".join(cur))
            cur, n = [], 0
        cur.append(line)
        n += k
    return out + (["\n".join(cur)] if cur else [])


def gliner_entities(text: str, threshold: float = 0.5, with_regex: bool = True) -> list[dict]:
    """GLiNER-PII spans, plus the regex patterns above for anything GLiNER did not cover."""
    out = []
    for chunk in _chunks(text):
        if chunk.strip():
            for e in _gliner().predict_entities(chunk, list(GLINER_LABELS), threshold=threshold):
                out.append({"type": GLINER_LABELS[e["label"]], "text": e["text"].strip(), "score": round(float(e["score"]), 3)})
    if with_regex:
        seen = "\n".join(e["text"] for e in out)
        out += [e for e in regex_entities(text) if e["text"] not in seen]
    return [e for e in out if e["text"]]


# ------------------------------------------------------------------ Presidio Image Redactor (Tesseract + spaCy)
PRESIDIO_TYPES = {
    "PERSON": "PERSON", "EMAIL_ADDRESS": "EMAIL", "PHONE_NUMBER": "PHONE", "LOCATION": "ADDRESS",
    "DATE_TIME": "BIRTH_DATE",  # Presidio flags every date; it has no notion of "birth date"
    "US_SSN": "GOV_ID", "US_ITIN": "GOV_ID", "US_DRIVER_LICENSE": "GOV_ID", "US_PASSPORT": "GOV_ID", "UK_NHS": "GOV_ID",
    "CREDIT_CARD": "FINANCIAL", "IBAN_CODE": "FINANCIAL", "US_BANK_NUMBER": "FINANCIAL", "CRYPTO": "FINANCIAL",
}
_TESS_LANG = {"pt": "por", "en": "eng"}


def _setup_tesseract() -> None:
    """Point pytesseract at a Tesseract unpacked in the home directory (no root), if there is one."""
    import pytesseract
    home = Path(os.environ.get("PIIBENCH_TESSERACT", Path.home() / ".local/opt/tesseract"))
    exe = home / "usr/bin/tesseract"
    if exe.exists():
        pytesseract.pytesseract.tesseract_cmd = str(exe)
        lib = str(home / "usr/lib/x86_64-linux-gnu")
        if lib not in os.environ.get("LD_LIBRARY_PATH", ""):
            os.environ["LD_LIBRARY_PATH"] = lib + ":" + os.environ.get("LD_LIBRARY_PATH", "")
        os.environ.setdefault("TESSDATA_PREFIX", str(home / "usr/share/tesseract-ocr/5/tessdata"))


@lru_cache(maxsize=1)
def _presidio():
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    from presidio_analyzer.recognizer_registry import RecognizerRegistry
    from presidio_image_redactor import ImageAnalyzerEngine
    _setup_tesseract()
    # Same label filter as Presidio's default configuration (organisations and generic spaCy labels are not PII).
    ignore = ["ORGANIZATION", "CARDINAL", "EVENT", "LANGUAGE", "LAW", "MONEY", "ORDINAL", "PERCENT", "PRODUCT",
              "QUANTITY", "WORK_OF_ART", "MISC", "O"]
    nlp = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "en", "model_name": "en_core_web_lg"}, {"lang_code": "pt", "model_name": "pt_core_news_lg"}],
        "ner_model_configuration": {"labels_to_ignore": ignore}}).create_engine()
    registry = RecognizerRegistry(supported_languages=["en", "pt"])
    registry.load_predefined_recognizers(languages=["en", "pt"], nlp_engine=nlp)
    analyzer = AnalyzerEngine(nlp_engine=nlp, registry=registry, supported_languages=["en", "pt"])
    return ImageAnalyzerEngine(analyzer_engine=analyzer)


def presidio_entities(image_path: str | Path, lang: str = "en") -> dict:
    """Stock Presidio image analysis: Tesseract OCR -> spaCy NER + pattern recognizers -> word boxes.

    Returns {"entities": [{"type", "text", "boxes": [[x1, y1, x2, y2] px, ...]}], "ocr_text"}.
    """
    from PIL import Image
    engine = _presidio()
    image = Image.open(image_path).convert("RGB")
    ocr = engine.ocr.perform_ocr(image, lang=_TESS_LANG.get(lang, "eng"))
    text = engine.ocr.get_text_from_ocr_dict(ocr)
    results = engine.analyzer_engine.analyze(text=text, language=lang if lang in _TESS_LANG else "en")
    boxes = engine.map_analyzer_results_to_bounding_boxes(results, ocr, text, [])
    by_span: dict = {}
    for b in boxes:
        by_span.setdefault((b.start, b.end, b.entity_type), []).append(
            [float(b.left), float(b.top), float(b.left + b.width), float(b.top + b.height)])
    out = []
    for r in results:
        value = text[r.start:r.end].strip()
        if value:
            out.append({"type": PRESIDIO_TYPES.get(r.entity_type, "OTHER_ID"), "text": value, "presidio_type": r.entity_type,
                        "score": round(float(r.score), 3), "boxes": by_span.get((r.start, r.end, r.entity_type), [])})
    return {"entities": out, "ocr_text": text}
