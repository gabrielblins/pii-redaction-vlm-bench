"""Evaluation metrics (pure Python, no third-party deps).

Three families, all computed per document and micro-averaged by `aggregate`:

1. Value-level detection  -- did the model *name* each PII value? Modality
   independent, so text vs. image vs. scan results are directly comparable.
2. Text redaction         -- character-level leakage / over-redaction.
3. Image redaction        -- pixel-area leakage / over-redaction from boxes.
"""
from __future__ import annotations

from collections import defaultdict
from difflib import SequenceMatcher

from .taxonomy import norm_value

Box = list[float]


# ----------------------------------------------------------------- value level
def value_similarity(a: str, b: str) -> float:
    na, nb = norm_value(a), norm_value(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    return SequenceMatcher(None, na, nb, autojunk=False).ratio()


def match_values(gold: list[dict], pred: list[dict], threshold: float = 0.85, cover: float = 0.6) -> dict:
    """Value-level detection counts between unique gold and predicted values.

    gold / pred items: {"type": LABEL, "text": str}. Granularity is ambiguous by
    nature (one "street, city, postcode" string vs. three separate values), so
    matching tolerates merges:
      * a gold value is FOUND if some prediction is similar to it (>= threshold)
        or contains it;
      * a prediction is CORRECT if it is similar to a gold value, or if the gold
        values it contains make up >= `cover` of its length (so "the whole page"
        as one entity earns nothing).
    Returns gold_found / pred_ok (and *_typed, requiring the right label too),
    n_gold, n_pred and per-gold-label recall counts.
    """
    def uniq(items):
        seen, out = set(), []
        for it in items:
            k = norm_value(it["text"])
            if k and k not in seen:
                seen.add(k)
                out.append({**it, "_n": k})
        return out

    g, p = uniq(gold), uniq(pred)
    sim = [[value_similarity(gi["text"], pj["text"]) >= threshold for pj in p] for gi in g]
    inside = [[len(gi["_n"]) >= 3 and gi["_n"] in pj["_n"] for pj in p] for gi in g]

    gold_found = gold_found_typed = 0
    by_label = defaultdict(lambda: [0, 0])  # label -> [found, total]
    for i, gi in enumerate(g):
        hits = [j for j in range(len(p)) if sim[i][j] or inside[i][j]]
        by_label[gi["type"]][1] += 1
        if hits:
            gold_found += 1
            by_label[gi["type"]][0] += 1
            gold_found_typed += any(p[j]["type"] == gi["type"] for j in hits)

    pred_ok = pred_ok_typed = 0
    for j, pj in enumerate(p):
        similar = [i for i in range(len(g)) if sim[i][j]]
        contained = [i for i in range(len(g)) if inside[i][j]]
        covered = sum(len(g[i]["_n"]) for i in contained) / len(pj["_n"])
        if similar or covered >= cover:
            pred_ok += 1
            pred_ok_typed += any(g[i]["type"] == pj["type"] for i in similar + contained)
    return {"gold_found": gold_found, "gold_found_typed": gold_found_typed, "pred_ok": pred_ok,
            "pred_ok_typed": pred_ok_typed, "n_gold": len(g), "n_pred": len(p),
            "by_label": {k: tuple(v) for k, v in by_label.items()}}


# ------------------------------------------------------------------ text level
def text_redaction(text: str, gold_spans: list[list[int]], pred_spans: list[list[int]]) -> dict:
    """Character-level counts. Whitespace is ignored on both sides."""
    n = len(text)
    gold = [False] * n
    pred = [False] * n
    for s, e in gold_spans:
        for i in range(max(0, s), min(n, e)):
            gold[i] = True
    for s, e in pred_spans:
        for i in range(max(0, s), min(n, e)):
            pred[i] = True
    ink = [not c.isspace() for c in text]
    gold_chars = sum(g and k for g, k in zip(gold, ink))
    leaked = sum(g and k and not p for g, p, k in zip(gold, pred, ink))
    safe_chars = sum(k and not g for g, k in zip(gold, ink))
    over = sum(p and k and not g for g, p, k in zip(gold, pred, ink))
    full = 0
    for s, e in gold_spans:
        if all(pred[i] or not ink[i] for i in range(max(0, s), min(n, e))):
            full += 1
    return {"pii_units": gold_chars, "leaked_units": leaked, "safe_units": safe_chars,
            "over_units": over, "mentions": len(gold_spans), "mentions_redacted": full}


# ----------------------------------------------------------------- image level
def area(b: Box) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def iou(a: Box, b: Box) -> float:
    inter = area([max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])])
    union = area(a) + area(b) - inter
    return inter / union if union > 0 else 0.0


def union_area(boxes: list[Box]) -> float:
    """Exact area of a union of axis-aligned boxes (coordinate compression)."""
    boxes = [b for b in boxes if area(b) > 0]
    if not boxes:
        return 0.0
    xs = sorted({b[0] for b in boxes} | {b[2] for b in boxes})
    total = 0.0
    for x1, x2 in zip(xs, xs[1:]):
        ys = sorted((b[1], b[3]) for b in boxes if b[0] <= x1 and b[2] >= x2)
        cur_s, cur_e = None, None
        for s, e in ys:
            if cur_e is None or s > cur_e:
                if cur_e is not None:
                    total += (cur_e - cur_s) * (x2 - x1)
                cur_s, cur_e = s, e
            else:
                cur_e = max(cur_e, e)
        if cur_e is not None:
            total += (cur_e - cur_s) * (x2 - x1)
    return total


def coverage(target: Box, masks: list[Box]) -> float:
    """Fraction of `target` covered by the union of `masks`."""
    a = area(target)
    if a <= 0:
        return 0.0
    clipped = [[max(m[0], target[0]), max(m[1], target[1]), min(m[2], target[2]), min(m[3], target[3])]
               for m in masks]
    return union_area(clipped) / a


def image_redaction(gold_entities: list[dict], pred_boxes: list[Box], words: list[dict] | None = None,
                    full_thr: float = 0.9, hit_thr: float = 0.5, iou_thr: float = 0.5) -> dict:
    """Area-level counts from predicted redaction boxes.

    gold_entities: [{"boxes": [Box, ...]}], one item per PII mention.
    words: optional [{"box": Box, "pii": bool}] to measure over-redaction on
    non-PII words (the utility cost of the redaction).
    """
    pii_area = leaked = 0.0
    mentions = redacted = 0
    for ent in gold_entities:
        boxes = ent.get("boxes") or []
        if not boxes:
            continue
        mentions += 1
        a = sum(area(b) for b in boxes)
        cov = sum(coverage(b, pred_boxes) * area(b) for b in boxes)
        pii_area += a
        leaked += a - cov
        redacted += (cov / a if a else 0.0) >= full_thr
    # box-level detection at a fixed IoU (comparable to LeakageBench / WebPII style scores)
    gold_boxes = [b for ent in gold_entities for b in (ent.get("boxes") or [])]
    pairs = sorted(((iou(g, p), i, j) for i, g in enumerate(gold_boxes) for j, p in enumerate(pred_boxes)),
                   reverse=True)
    used_g, used_p = set(), set()
    for score, i, j in pairs:
        if score < iou_thr:
            break
        if i not in used_g and j not in used_p:
            used_g.add(i)
            used_p.add(j)
    safe = over = 0
    for w in words or []:
        if w.get("pii"):
            continue
        safe += 1
        over += coverage(w["box"], pred_boxes) >= hit_thr
    return {"pii_units": pii_area, "leaked_units": leaked, "safe_units": safe, "over_units": over,
            "mentions": mentions, "mentions_redacted": redacted,
            "box_tp": len(used_g), "n_gold_boxes": len(gold_boxes), "n_pred_boxes": len(pred_boxes)}


# ------------------------------------------------------------------ aggregation
def _prf(tp_pred: float, n_pred: float, tp_gold: float, n_gold: float) -> tuple[float, float, float]:
    p = tp_pred / n_pred if n_pred else 0.0
    r = tp_gold / n_gold if n_gold else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def aggregate(per_doc: list[dict]) -> dict:
    """Micro-average a list of {"det": match_values(), "red": *_redaction()} dicts."""
    out: dict = {"n_docs": len(per_doc)}
    det = [d["det"] for d in per_doc if d.get("det")]
    if det:
        t = lambda k: sum(d[k] for d in det)  # noqa: E731
        out["det_precision"], out["det_recall"], out["det_f1"] = _prf(
            t("pred_ok"), t("n_pred"), t("gold_found"), t("n_gold"))
        out["det_typed_precision"], out["det_typed_recall"], out["det_typed_f1"] = _prf(
            t("pred_ok_typed"), t("n_pred"), t("gold_found_typed"), t("n_gold"))
        labels: dict = defaultdict(lambda: [0, 0])
        for d in det:
            for lab, (found, total) in d["by_label"].items():
                labels[lab][0] += found
                labels[lab][1] += total
        out["recall_by_label"] = {k: (v[0] / v[1] if v[1] else 0.0) for k, v in sorted(labels.items())}
    red = [d["red"] for d in per_doc if d.get("red")]
    if red:
        s = lambda k: sum(d[k] for d in red)  # noqa: E731
        out["leak_rate"] = s("leaked_units") / s("pii_units") if s("pii_units") else 0.0
        out["over_redaction"] = s("over_units") / s("safe_units") if s("safe_units") else 0.0
        out["mention_redaction_recall"] = s("mentions_redacted") / s("mentions") if s("mentions") else 0.0
        # share of documents with zero residual PII -- the number that matters in practice
        # (documents without any boxed mention -- some external pages -- are left out)
        with_pii = [d for d in red if d["mentions"]]
        out["doc_fully_redacted"] = (sum(d["mentions_redacted"] == d["mentions"] for d in with_pii) / len(with_pii)
                                     if with_pii else 0.0)
        if any("box_tp" in d for d in red):
            tp = sum(d.get("box_tp", 0) for d in red)
            out["box_precision"], out["box_recall"], out["box_f1"] = _prf(
                tp, sum(d.get("n_pred_boxes", 0) for d in red), tp, sum(d.get("n_gold_boxes", 0) for d in red))
    return out
