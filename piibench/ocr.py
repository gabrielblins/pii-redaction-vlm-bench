"""OCR adapter -> word-level boxes. Results are cached per image.

Engine: RapidOCR (pip-only, ONNX, CPU). Words are the space-separated tokens of
each recognised line; each token takes the engine's own word box(es). Only when
the engine's words do not spell the line is the line box split proportionally
to character counts (the first version of this adapter did that for every
line, which left boxes a few pixels short on wide glyphs and on skewed scans).

Cached word: {"text", "box" [x1,y1,x2,y2], "line" index, "ly" [y1,y2] of its line}.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _engine():
    import os
    from rapidocr import RapidOCR
    threads = int(os.environ.get("PIIBENCH_OCR_THREADS", "0"))  # set when several processes share the CPU
    return RapidOCR(params={"EngineConfig.onnxruntime.intra_op_num_threads": threads}) if threads else RapidOCR()


def _split_line(text: str, quad) -> list[dict]:
    xs, ys = [p[0] for p in quad], [p[1] for p in quad]
    x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
    n = max(1, len(text))
    words, pos = [], 0
    for tok in text.split(" "):
        if tok:
            a, b = pos / n, (pos + len(tok)) / n
            words.append({"text": tok, "box": [x1 + a * (x2 - x1), y1, x1 + b * (x2 - x1), y2]})
        pos += len(tok) + 1
    return words


def _line_words(text: str, quad, word_results) -> list[dict]:
    words = _split_line(text, quad)
    spans, pos = [], 0  # character range (spaces ignored) -> engine word box
    for item in word_results or []:
        tok, q = item[0].replace(" ", ""), item[2]
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        spans.append((pos, pos + len(tok), [float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys))]))
        pos += len(tok)
    if spans and pos == len(text.replace(" ", "")):
        pos = 0
        for w in words:
            a, b = pos, pos + len(w["text"])
            pos = b
            hit = [bx for s, e, bx in spans if s < b and e > a]
            if hit:
                w["box"] = [min(h[0] for h in hit), min(h[1] for h in hit), max(h[2] for h in hit), max(h[3] for h in hit)]
    return words


def ocr_words(image: str | Path, cache: str | Path | None = None) -> list[dict]:
    if cache and Path(cache).exists():
        return json.loads(Path(cache).read_text())
    res = _engine()(str(image), return_word_box=True)
    words: list[dict] = []
    if res is not None and getattr(res, "txts", None):
        per_line = getattr(res, "word_results", None) or [None] * len(res.txts)
        lines = sorted(zip(res.boxes.tolist(), res.txts, per_line),
                       key=lambda bt: (min(p[1] for p in bt[0]), min(p[0] for p in bt[0])))
        for n, (quad, text, wr) in enumerate(lines):
            ly = [min(p[1] for p in quad), max(p[1] for p in quad)]
            words += [{**w, "line": n, "ly": ly} for w in _line_words(text, quad, wr)]
    if cache:
        Path(cache).parent.mkdir(parents=True, exist_ok=True)
        Path(cache).write_text(json.dumps(words, ensure_ascii=False))
    return words


def words_to_text(words: list[dict]) -> str:
    """Rebuild reading-order text (one output line per OCR text line)."""
    lines, last_y = [], None
    for w in words:
        y1, y2 = w.get("ly") or (w["box"][1], w["box"][3])
        if last_y is None or abs(y1 - last_y) > 0.5 * (y2 - y1):
            lines.append([])
        lines[-1].append(w["text"])
        last_y = y1
    return "\n".join(" ".join(l) for l in lines)
