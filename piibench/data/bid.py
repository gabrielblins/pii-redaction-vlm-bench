"""BID Dataset sample (Brazilian identity documents: RG, CPF, CNH; no licence stated).

  gdown 144EqqmMtCziua9iYo-3afUEvZrJVxUXU    # "BID Sample Dataset.zip", unzip into data/raw/bid/extracted
  python -m piibench.data.bid [--per-class 20]

The source gives one box + transcription per text line and no field types, and its
personal values are synthetic (random names, numbers and dates on real card layouts).
Lines are typed here by content only, keeping what can be typed reliably:

  GOV_ID      CPF / RG patterns, or a run of 8+ digits (registration and document numbers)
  PERSON      2+ alphabetic words, none of them a word of the card boilerplate (holder and parents)
  BIRTH_DATE  the only full date on a CPF card

Everything else that is not boilerplate (other dates, birthplace, issuing office,
observations) is left untyped: it is neither required nor counted against a system.
So only recall-type numbers (detection recall, leak, fully redacted) mean anything
on this set; precision does not. Boilerplate = a line that repeats on 3+ cards.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from collections import Counter
from pathlib import Path

from ..llm import ROOT
from . import shuffle_samples
from ..taxonomy import norm_value

CLASSES = ["CNH_Aberta", "CNH_Frente", "CNH_Verso", "CPF_Frente", "RG_Aberto", "RG_Verso"]  # the ones that carry personal values
_ROW = re.compile(r"^\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s?(.*)$")
_CPF = re.compile(r"^\d{3}\.?\d{3}\.?\d{3}-?\d{2}$")
_RG = re.compile(r"^\d{1,2}\.?\d{3}\.?\d{3}-?[\dXx]$")
_DATE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
_NAME = re.compile(r"^[A-Za-zÀ-ÿ']+(?: [A-Za-zÀ-ÿ']+)+$")
_PLACE = re.compile(r"[-/ ](?:AC|AL|AP|AM|BA|CE|DF|ES|GO|MA|MT|MS|MG|PA|PB|PR|PE|PI|RJ|RN|RS|RO|RR|SC|SP|SE|TO)$")


def read_lines(path: Path) -> list[tuple[list[float], str]]:
    out = []
    for raw in path.read_text(encoding="latin-1").splitlines()[1:]:
        m = _ROW.match(raw)
        if m and m.group(5).strip():  # rows with polygon coordinates instead of x, y, w, h are skipped
            x, y, w, h = (int(m.group(i)) for i in range(1, 5))
            out.append(([float(x), float(y), float(x + w), float(y + h)], m.group(5).strip()))
    return out


def label(text: str, boilerplate: set[str], vocab: set[str], kind: str, n_dates: int) -> str | None:
    compact = text.replace(" ", "")
    if _CPF.match(compact) or _RG.match(compact) or re.fullmatch(r"\d{8,}", compact):
        return "GOV_ID"
    if _DATE.match(compact):
        return "BIRTH_DATE" if kind == "CPF_Frente" and n_dates == 1 else None
    if norm_value(text) in boilerplate:
        return None
    if _NAME.match(text) and not _PLACE.search(text) and text.upper() == text:
        # state-specific headers ("ESTADO DO MARANHÃO") repeat too rarely to be caught as whole lines
        return None if any(w in vocab for w in text.split() if len(w) >= 4) else "PERSON"
    return None


def main() -> None:
    from PIL import Image
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-class", type=int, default=20)
    a = ap.parse_args()
    src = next((ROOT / "data" / "raw" / "bid" / "extracted").glob("*/"))
    out = ROOT / "data" / "processed" / "bid" / "orig"
    (out / "images").mkdir(parents=True, exist_ok=True)

    docs = {p: read_lines(p) for c in CLASSES for p in sorted((src / c).glob("*_gt_ocr.txt"))}
    seen = Counter(v for lines in docs.values() for v in {norm_value(t) for _, t in lines})
    boilerplate = {v for v, n in seen.items() if n >= 3}
    vocab = {w for lines in docs.values() for _, t in lines if norm_value(t) in boilerplate
             for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", t.upper())}

    n = 0
    stats: Counter = Counter()
    with open(out / "samples.jsonl", "w", encoding="utf-8") as g:
        for c in CLASSES:
            kept = 0
            for p in sorted((src / c).glob("*_gt_ocr.txt")):
                lines = docs[p]
                n_dates = sum(bool(_DATE.match(t.replace(" ", ""))) for _, t in lines)
                entities = [{"type": lab, "text": t, "boxes": [box]} for box, t in lines
                            if (lab := label(t, boilerplate, vocab, c, n_dates))]
                if not entities or kept >= a.per_class:
                    continue
                kept += 1
                stem = p.name.replace("_gt_ocr.txt", "")
                name = f"{c}_{stem}.jpg"
                shutil.copyfile(p.with_name(f"{stem}_in.jpg"), out / "images" / name)
                w, h = Image.open(out / "images" / name).size
                g.write(json.dumps({"id": f"{c}_{stem}", "lang": "pt", "kind": c, "image": f"images/{name}",
                                    "width": w, "height": h, "entities": entities}, ensure_ascii=False) + "\n")
                n += 1
                stats.update(e["type"] for e in entities)
    shuffle_samples(out / "samples.jsonl")
    print(f"bid: {n} cards, {dict(stats)} -> {out}")


if __name__ == "__main__":
    main()
