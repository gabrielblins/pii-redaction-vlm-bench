"""Loaders that convert external datasets into the benchmark's sample format.

Each loader writes data/processed/<name>/orig/{samples.jsonl, images/}. A sample is
{"id", "lang", "kind", "image", "width", "height", "entities": [{"type", "text", "boxes"}]}
plus "text" (with entity "span"s) when the source has the true page text. External
sets have no word boxes, so oracle grounding and over-redaction are not available.
"""


def shuffle_samples(path) -> None:
    """Reorder a samples.jsonl by a hash of the id, so that `--limit N` takes a mixed subset."""
    import hashlib
    import json
    from pathlib import Path
    lines = [l for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    lines.sort(key=lambda l: hashlib.md5(json.loads(l)["id"].encode()).hexdigest())
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def ink_box(gray, box: list[float], min_contrast: int = 48) -> list[float]:
    """Shrink an annotation box to the ink inside it (pixels that differ from the box's background).

    Source boxes on rendered pages include padding around the glyphs, so a perfectly good tight
    redaction box covers only ~60% of them. `gray` is a 2-D numpy array of the page.
    """
    import numpy as np
    x1, y1, x2, y2 = (int(round(v)) for v in box)
    crop = gray[max(0, y1):y2, max(0, x1):x2].astype(int)
    if crop.size == 0:
        return box
    ink = np.abs(crop - int(np.median(crop))) >= min_contrast
    rows, cols = np.where(ink.any(axis=1))[0], np.where(ink.any(axis=0))[0]
    if len(rows) < 3 or len(cols) < 3:
        return box
    return [float(max(0, x1) + cols[0]), float(max(0, y1) + rows[0]), float(max(0, x1) + cols[-1] + 1), float(max(0, y1) + rows[-1] + 1)]
