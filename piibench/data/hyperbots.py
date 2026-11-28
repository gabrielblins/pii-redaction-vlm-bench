"""hyperbots-inc/synthetic-pii-redaction (CC BY 4.0): 100 synthetic enterprise pages, typed PII boxes.

  hf download hyperbots-inc/synthetic-pii-redaction --repo-type dataset --local-dir data/raw/hyperbots
  python -m piibench.data.hyperbots
"""
from __future__ import annotations

import json
import shutil

from ..llm import ROOT
from . import ink_box, shuffle_samples

TYPES = {"PERSON_NAME": "PERSON", "EMAIL": "EMAIL", "PHONE": "PHONE", "ADDRESS": "ADDRESS", "DATE_OF_BIRTH": "BIRTH_DATE",
         "NATIONAL_ID": "GOV_ID", "PASSPORT_NUMBER": "GOV_ID", "ACCOUNT_NUMBER": "FINANCIAL", "IBAN": "FINANCIAL"}


def main() -> None:
    import numpy as np
    from PIL import Image
    src = ROOT / "data" / "raw" / "hyperbots" / "data" / "test"
    out = ROOT / "data" / "processed" / "hyperbots" / "orig"
    (out / "images").mkdir(parents=True, exist_ok=True)
    n = ents = 0
    with open(src / "metadata.jsonl", encoding="utf-8") as f, open(out / "samples.jsonl", "w", encoding="utf-8") as g:
        for line in f:
            r = json.loads(line)
            shutil.copyfile(src / r["file_name"], out / "images" / r["file_name"])
            img = Image.open(src / r["file_name"])
            w, h = img.size
            gray = np.asarray(img.convert("L"))
            entities = [{"type": TYPES[e["type"]], "subtype": e["type"].lower(), "text": e["text"],
                         "span": [e["start"], e["end"]], "boxes": [ink_box(gray, b) for b in e["bboxes"]],
                         "boxes_src": [[float(v) for v in b] for b in e["bboxes"]]}
                        for e in r["pii"]]
            g.write(json.dumps({"id": r["id"], "lang": "en", "kind": r["doc_type"], "text": r["ocr_text"],
                                "image": f"images/{r['file_name']}", "width": w, "height": h, "entities": entities},
                               ensure_ascii=False) + "\n")
            n, ents = n + 1, ents + len(entities)
    shuffle_samples(out / "samples.jsonl")
    print(f"hyperbots: {n} pages, {ents} PII mentions -> {out}")


if __name__ == "__main__":
    main()
