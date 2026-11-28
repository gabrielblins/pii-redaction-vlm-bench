"""Locate predicted PII strings inside a document.

A document is a list of *words* in reading order. Each word is a dict with
"text" and either "span" ([start, end) character offsets, text modality) or
"box" ([x1, y1, x2, y2] pixels, image modality) -- or both.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from .taxonomy import norm_value


def text_to_words(text: str) -> list[dict]:
    return [{"text": m.group(), "span": [m.start(), m.end()]} for m in re.finditer(r"\S+", text)]


def find_words(value: str, words: list[dict], fuzzy: float = 0.85) -> list[list[int]]:
    """Return every run of word indices whose concatenation matches `value`.

    Exact (normalised) substring matches are preferred; if there is none, the
    best fuzzy window with similarity >= `fuzzy` is returned (at most one).
    """
    target = norm_value(value)
    if len(target) < 2 or not words:
        return []
    norms = [norm_value(w["text"]) for w in words]
    owner: list[int] = []  # char index in the concatenation -> word index
    for i, n in enumerate(norms):
        owner += [i] * len(n)
    joined = "".join(norms)

    hits, start = [], 0
    while (pos := joined.find(target, start)) != -1:
        idx = sorted(set(owner[pos:pos + len(target)]))
        hits.append(idx)
        start = pos + len(target)
    if hits or fuzzy >= 1.0:
        return hits

    n_tok = max(1, len(value.split()))
    best, best_run = 0.0, None
    for size in {max(1, n_tok - 1), n_tok, n_tok + 1}:
        for i in range(0, len(words) - size + 1):
            cand = "".join(norms[i:i + size])
            if not cand or abs(len(cand) - len(target)) > 0.4 * len(target):
                continue
            score = SequenceMatcher(None, target, cand, autojunk=False).ratio()
            if score > best:
                best, best_run = score, list(range(i, i + size))
    return [best_run] if best_run is not None and best >= fuzzy else []


def spans_for(value: str, text: str, words: list[dict] | None = None, fuzzy: float = 0.85) -> list[list[int]]:
    """Character spans of `value` in `text` (exact first, then word-level fuzzy)."""
    pat = r"\s+".join(re.escape(p) for p in value.split())
    if pat:
        exact = [[m.start(), m.end()] for m in re.finditer(pat, text, flags=re.IGNORECASE)]
        if exact:
            return exact
    words = words if words is not None else text_to_words(text)
    return [[words[r[0]]["span"][0], words[r[-1]]["span"][1]] for r in find_words(value, words, fuzzy)]


def boxes_for(value: str, words: list[dict], fuzzy: float = 0.85) -> list[list[float]]:
    """Pixel boxes covering `value`: one box per text line of each matched run."""
    out = []
    for run in find_words(value, words, fuzzy):
        out += merge_line_boxes([words[i]["box"] for i in run])
    return out


def merge_line_boxes(boxes: list[list[float]]) -> list[list[float]]:
    """Union consecutive word boxes that sit on the same text line."""
    lines: list[list[float]] = []
    for b in boxes:
        if lines:
            a = lines[-1]
            overlap = min(a[3], b[3]) - max(a[1], b[1])
            if overlap > 0.5 * min(a[3] - a[1], b[3] - b[1]):
                lines[-1] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                continue
        lines.append(list(b))
    return lines
