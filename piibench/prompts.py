"""Prompts. One shared instruction block so text and image arms differ only in input."""
from __future__ import annotations

from .taxonomy import LABELS

_TAXONOMY = "\n".join(f"- {k}: {v}" for k, v in LABELS.items())

SYSTEM = f"""You are a PII (personally identifiable information) detection engine used to redact documents before they are shared.

Find every piece of information that identifies or belongs to a *natural person* in the input. Use exactly these types:
{_TAXONOMY}

Rules:
- Copy each value verbatim, character by character, exactly as it appears (keep punctuation and accents; do not translate, normalise or complete it).
- Report every distinct value once. Do not report field labels ("Name:", "CPF:"), only the values.
- Do NOT report information about companies or institutions (company names, company tax IDs such as CNPJ/EIN, business phone lines), document/order/invoice numbers, prices, or dates that are not a birth date.
- The document may be in Portuguese or English.
- Output only JSON, no commentary."""

_SCHEMA_TEXT = '{"entities": [{"type": "<TYPE>", "text": "<verbatim value>"}]}'
_SCHEMA_BOX = ('{"entities": [{"type": "<TYPE>", "text": "<verbatim value>", "box": [x1, y1, x2, y2]}]}\n'
               '"box" is the tight bounding box of the value in the image, as integers normalised to '
               '0-1000 (x1,y1 = top-left; x2,y2 = bottom-right; x is horizontal, y is vertical; '
               '0,0 is the top-left corner of the image). If a value spans several lines, emit one '
               'entity per line.')


def text_messages(text: str) -> list[dict]:
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Return JSON in this format: {_SCHEMA_TEXT}\n\nDocument:\n<<<\n{text}\n>>>"}]


# The shared rule "report every distinct value once" suits the arms that return strings (every
# occurrence is then located by string matching). With boxes it leaves the 2nd, 3rd... occurrence
# of a value uncovered, so the vlm_box_all arm overrides it.
_ALL_OCCURRENCES = (' Exception to the rules above: report every occurrence. If the same value appears in several '
                    'places on the page, emit one entity, with its own box, for each place.')


def image_messages(image: dict, with_boxes: bool, all_occurrences: bool = False) -> list[dict]:
    schema = _SCHEMA_BOX if with_boxes else _SCHEMA_TEXT
    extra = _ALL_OCCURRENCES if with_boxes and all_occurrences else ""
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": [
                {"type": "text", "text": f"The document is the attached image. Return JSON in this format: {schema}{extra}"},
                image]}]
