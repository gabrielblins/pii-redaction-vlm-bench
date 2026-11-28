"""WebPII (Apache-2.0 / CC BY 4.0 / ODbL): rendered e-commerce pages with synthetic personal values.

  curl -L -o data/raw/webpii/test-00000-of-00002.parquet \\
       https://huggingface.co/datasets/WebPII/webpii/resolve/main/data/test-00000-of-00002.parquet
  python -m piibench.data.webpii [--n 100]

Only the "full" variant (form completely filled) of the first test shard is used, taken
round-robin over page types. WebPII's own notion of PII is wider than ours (country,
state, promo codes, gift messages, store pick-up locations, card brand); only keys that
map onto the benchmark taxonomy become gold, the rest is left untyped. Values typed into form fields are boxed by the
whole field in the source, not by the text, so they count for detection but carry no
box here; redaction metrics use only values rendered as page text.
"""
from __future__ import annotations

import argparse
import io
import json
from collections import Counter, defaultdict

from ..llm import ROOT
from . import ink_box, shuffle_samples

_SKIP = ("COUNTRY", "STATE", "PROMO", "MESSAGE", "INSTRUCTIONS", "IMAGE", "DERIVED",
         "LOCATION", "CARD_TYPE")   # LOCATIONn_* are store pick-up points, not a person's address
_MAP = (("NAME", "PERSON"), ("EMAIL", "EMAIL"), ("PHONE", "PHONE"), ("STREET", "ADDRESS"), ("CITY", "ADDRESS"),
        ("POSTCODE", "ADDRESS"), ("CARD", "FINANCIAL"), ("SECURITY_CODE", "FINANCIAL"))


def key_type(key: str) -> str | None:
    if key == "PII_CITY_STATE_ZIP":
        return "ADDRESS"
    if any(s in key for s in _SKIP):
        return None
    return next((lab for frag, lab in _MAP if frag in key), None)


def main() -> None:
    import numpy as np
    import pyarrow.parquet as pq
    from PIL import Image
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    a = ap.parse_args()
    out = ROOT / "data" / "processed" / "webpii" / "orig"
    (out / "images").mkdir(parents=True, exist_ok=True)
    table = pq.read_table(ROOT / "data" / "raw" / "webpii" / "test-00000-of-00002.parquet")
    meta = table.select(["source_id", "variant", "page_type"]).to_pylist()
    by_type = defaultdict(list)
    for i, r in enumerate(meta):
        if r["variant"] == "full":
            by_type[r["page_type"]].append(i)
    picked: list[int] = []
    while len(picked) < a.n and any(by_type.values()):  # round-robin over page types
        for rows in by_type.values():
            if rows and len(picked) < a.n:
                picked.append(rows.pop(0))

    stats: Counter = Counter()
    with open(out / "samples.jsonl", "w", encoding="utf-8") as g:
        for i in sorted(picked):
            r = table.slice(i, 1).to_pylist()[0]
            groups: dict = {}
            for e in json.loads(r["pii_elements_json"]):
                value = str(e.get("value") or "").strip()
                lab = key_type(e["key"])
                if not lab or not value or not e.get("visible") or e.get("clipped"):
                    continue
                ent = groups.setdefault((e["key"], value), {"type": lab, "subtype": e["key"].lower(), "text": value, "boxes": []})
                if e["element_type"] == "text":
                    ent["boxes"].append([e["bbox_x"], e["bbox_y"], e["bbox_x"] + e["bbox_width"], e["bbox_y"] + e["bbox_height"]])
            if not groups:
                continue
            name = f"{r['source_id']}_{r['variant']}.png"
            img = Image.open(io.BytesIO(r["image"]["bytes"]))
            img.save(out / "images" / name)
            gray = np.asarray(img.convert("L"))
            for ent in groups.values():
                ent["boxes_src"], ent["boxes"] = ent["boxes"], [ink_box(gray, b) for b in ent["boxes"]]
            g.write(json.dumps({"id": f"web_{r['source_id']}", "lang": "en", "kind": r["page_type"], "image": f"images/{name}",
                                "width": img.width, "height": img.height, "entities": list(groups.values())}, ensure_ascii=False) + "\n")
            stats.update(e["type"] + ("" if e["boxes"] else " (form field, no box)") for e in groups.values())
            stats["pages"] += 1
    shuffle_samples(out / "samples.jsonl")
    print(f"webpii: {dict(stats)} -> {out}")


if __name__ == "__main__":
    main()
