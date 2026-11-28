"""Run one pipeline x model over a dataset variant and store raw predictions.

  python -m piibench.run --dataset synth_pt --variant clean --pipeline vlm --model gemini-flash --limit 20

Predictions go to outputs/preds/<dataset>__<variant>__<pipeline>__<model>.jsonl
and the run is resumable (finished ids are skipped). Scoring is a separate,
free step: python -m piibench.evaluate
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .llm import ROOT, Client
from .pipelines import NO_MODEL, PIPELINES, predict


def load_samples(dataset: str, variant: str) -> tuple[list[dict], Path]:
    d = ROOT / "data" / "processed" / dataset / variant
    with open(d / "samples.jsonl", encoding="utf-8") as f:
        return [json.loads(l) for l in f], d


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--variant", default="clean")
    ap.add_argument("--pipeline", required=True, choices=sorted(PIPELINES))
    ap.add_argument("--model", default="none")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--token-budget", type=int, default=0,
                    help="stop starting new calls once this many tokens were used in this run (free daily quotas)")
    ap.add_argument("--max-cost", type=float, default=0.0, help="stop starting new calls after this many USD")
    a = ap.parse_args()

    samples, sdir = load_samples(a.dataset, a.variant)
    if a.limit:
        samples = samples[:a.limit]
    needs_llm = a.pipeline not in NO_MODEL
    client = Client() if needs_llm else None
    out = ROOT / "outputs" / "preds" / f"{a.dataset}__{a.variant}__{a.pipeline}__{a.model if needs_llm else 'none'}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {json.loads(l)["id"] for l in out.read_text(encoding="utf-8").splitlines() if l.strip()}
    todo = [s for s in samples if s["id"] not in done]
    print(f"{out.name}: {len(done)} done, {len(todo)} to run")

    spent = {"cost": 0.0, "tokens": 0}  # fresh (non-cached) usage in this run

    def over_budget() -> bool:
        return bool((a.token_budget and spent["tokens"] >= a.token_budget)
                    or (a.max_cost and spent["cost"] >= a.max_cost))

    def work(s: dict) -> dict:
        if over_budget():
            return {"id": s["id"], "skipped": True}
        cache = ROOT / "outputs" / "ocr" / a.dataset / a.variant / f"{s['id']}.json"
        try:
            return {"id": s["id"], **predict(s, sdir, a.pipeline, client, a.model, cache)}
        except Exception as e:  # keep going; failed ids are retried on the next run
            return {"id": s["id"], "error": f"{type(e).__name__}: {e}"}

    ok = errors = skipped = 0
    with open(out, "a", encoding="utf-8") as f, ThreadPoolExecutor(a.workers if needs_llm or a.pipeline == "presidio" else 1) as pool:
        for i, fut in enumerate(as_completed([pool.submit(work, s) for s in todo]), 1):
            rec = fut.result()
            if rec.get("skipped"):
                skipped += 1
                continue
            if "error" in rec:
                errors += 1
                print(f"  ! {rec['id']}: {rec['error'][:200]}")
                continue
            usage = rec.get("usage") or {}
            if not rec.get("cached"):
                spent["cost"] += usage.get("cost") or 0
                spent["tokens"] += usage.get("total_tokens") or 0
            ok += 1
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            if i % 10 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}  this run: ${spent['cost']:.4f}, {spent['tokens']:,} tokens")
    left = f", {skipped} left for the next run (budget reached)" if skipped else ""
    print(f"finished: {ok} ok, {errors} errors{left} | ${spent['cost']:.4f}, {spent['tokens']:,} tokens")


if __name__ == "__main__":
    main()
