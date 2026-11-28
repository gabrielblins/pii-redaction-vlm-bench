#!/usr/bin/env python3
"""Budget-capped driver for the two studies.

  python scripts/main_study.py --models claude-haiku gemini-flash
  python scripts/main_study.py --models gpt-terra --token-cap 4400000     # free OpenAI quota
  python scripts/main_study.py --baselines                                # regex, GLiNER, Presidio (no key)
  python scripts/main_study.py --study external --models claude-haiku     # external datasets
  python scripts/main_study.py --study external --baselines

--study main      paired synthetic set (synth_pt, synth_en), all arms
--study main_en   more English documents for the models that ran on small subsets
--study external  hyperbots, BID and WebPII pages as they come (run scripts/ocr_all.py on them first)
--study external_boxes  box arm asked for one box per occurrence, on hyperbots and WebPII

For each model it walks the arms in priority order over both languages. Before
every run it re-reads what the model has already cost (from outputs/preds) and
passes the remainder as --max-cost, so a model can never exceed its cap; the
runs are resumable, so calling this again only does what is missing.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREDS = ROOT / "outputs" / "preds"
# (variant, pipeline) in priority order: if a cap is hit, the least important arms are the ones left out.
MAIN_ARMS = [("clean", "text"), ("clean", "vlm"), ("scan_hard", "vlm"), ("photo", "vlm"), ("scan", "vlm"),
             ("clean", "vlm_box"), ("scan_hard", "ocr_llm"), ("scan", "vlm_box"), ("scan", "ocr_llm")]
EXT_ARMS = [("orig", "vlm"), ("orig", "vlm_box"), ("orig", "ocr_llm"), ("orig", "text")]

# docs = documents per dataset; usd = spending cap for the model within the study (0 = not billed).
STUDIES = {
    "main": {
        "datasets": ["synth_pt", "synth_en"], "arms": MAIN_ARMS,
        "models": {
            "claude-haiku":  {"docs": 100, "usd": 1.5, "workers": 6},
            "gemini-flash":  {"docs": 100, "usd": 4.5, "workers": 2},   # new-account RPM limit on OpenRouter
            "qwen3vl-8b":    {"docs": 100, "usd": 1.5, "workers": 6},
            "qwen-27b":      {"docs": 100, "usd": 3.85, "workers": 6},  # +0.85 moved from Sonnet's unused cap
            "gemma-31b":     {"docs": 100, "usd": 0.6, "workers": 6},
            "mistral-small": {"docs": 100, "usd": 1.5, "workers": 6},
            "gemini-pro":    {"docs": 50,  "usd": 7.5, "workers": 2},
            "claude-sonnet": {"docs": 25,  "usd": 5.0, "workers": 4},
            # free daily OpenAI quota: cap by tokens (--token-cap), not dollars
            "gpt-terra":     {"docs": 100, "usd": 0.0, "workers": 6},
            "gpt-luna":      {"docs": 100, "usd": 0.0, "workers": 6},
            "gpt":           {"docs": 20,  "usd": 0.0, "workers": 4},
            # local (Ollama, one request at a time on a 16 GB GPU)
            "local-qwen3vl-8b": {"docs": 50, "usd": 0.0, "workers": 1},
            "local-gemma-12b":  {"docs": 50, "usd": 0.0, "workers": 1},
        },
    },
    # English is the focus of the study: bring the small frontier subsets and the local models up on synth_en.
    "main_en": {
        "datasets": ["synth_en"], "arms": MAIN_ARMS,
        "models": {
            "claude-sonnet": {"docs": 50, "usd": 3.6, "workers": 3},
            "gpt":           {"docs": 50, "usd": 0.0, "workers": 4},
            "gemma-26b":     {"docs": 100, "usd": 0.5, "workers": 6},
            "local-qwen3vl-8b": {"docs": 100, "usd": 0.0, "workers": 1},
            "local-gemma-12b":  {"docs": 100, "usd": 0.0, "workers": 1},
        },
    },
    # Box arm with "one box per occurrence" on the external English sets, whose pages repeat values.
    "external_boxes": {
        "datasets": ["hyperbots", "webpii"], "arms": [("orig", "vlm_box_all")],
        "models": {
            "claude-haiku":  {"docs": 100, "usd": 0.3, "workers": 6},
            "gemini-flash":  {"docs": 100, "usd": 1.0, "workers": 2},
            "qwen3vl-8b":    {"docs": 100, "usd": 0.4, "workers": 6},
            "qwen-27b":      {"docs": 100, "usd": 0.9, "workers": 6},
            "gemma-31b":     {"docs": 100, "usd": 0.2, "workers": 6},
            "gemma-26b":     {"docs": 100, "usd": 0.2, "workers": 6},
            "mistral-small": {"docs": 100, "usd": 0.3, "workers": 6},
            "gemini-pro":    {"docs": 50,  "usd": 1.5, "workers": 2},
            "claude-sonnet": {"docs": 25,  "usd": 0.8, "workers": 3},
            "gpt-terra":     {"docs": 100, "usd": 0.0, "workers": 6},
            "gpt-luna":      {"docs": 100, "usd": 0.0, "workers": 6},
            "gpt":           {"docs": 20,  "usd": 0.0, "workers": 4},
        },
    },
    "external": {
        "datasets": ["bid", "hyperbots", "webpii"], "arms": EXT_ARMS,
        "models": {
            "claude-haiku":  {"docs": 120, "usd": 1.0, "workers": 6},
            "gemini-flash":  {"docs": 120, "usd": 3.0, "workers": 2},
            "qwen3vl-8b":    {"docs": 120, "usd": 1.2, "workers": 6},
            "qwen-27b":      {"docs": 120, "usd": 2.5, "workers": 6},
            "gemma-31b":     {"docs": 120, "usd": 0.5, "workers": 6},
            "mistral-small": {"docs": 120, "usd": 1.0, "workers": 6},
            "gemma-26b":     {"docs": 120, "usd": 0.4, "workers": 6},
            "gemini-pro":    {"docs": 50,  "usd": 4.5, "workers": 2},
            "claude-sonnet": {"docs": 25,  "usd": 2.5, "workers": 4},
            # OpenAI key = data-sharing programme: fully synthetic sets only, so no BID (real card scans)
            "gpt-terra":     {"docs": 100, "usd": 0.0, "workers": 6, "datasets": ["hyperbots", "webpii"]},
            "gpt-luna":      {"docs": 100, "usd": 0.0, "workers": 6, "datasets": ["hyperbots", "webpii"]},
            "gpt":           {"docs": 20,  "usd": 0.0, "workers": 4, "datasets": ["hyperbots", "webpii"]},
            "local-qwen3vl-8b": {"docs": 50, "usd": 0.0, "workers": 1},
            "local-gemma-12b":  {"docs": 50, "usd": 0.0, "workers": 1},
        },
    },
}


def has_text(dataset: str, variant: str) -> bool:
    f = ROOT / "data" / "processed" / dataset / variant / "samples.jsonl"
    with open(f, encoding="utf-8") as fh:
        return "text" in json.loads(fh.readline())


def usage(model: str, datasets: list[str], arms: list[tuple[str, str]]) -> tuple[float, int]:
    """(USD, tokens) recorded for a model on the given datasets and arms."""
    cost = tokens = 0
    for f in PREDS.glob(f"*__{model}.jsonl"):
        ds, variant, pipeline, _ = f.stem.split("__")
        if ds not in datasets or (variant, pipeline) not in arms:
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            u = json.loads(line).get("usage") or {}
            cost += u.get("cost") or 0
            tokens += u.get("total_tokens") or 0
    return cost, tokens


def run(dataset: str, variant: str, pipeline: str, model: str = "none", **flags) -> None:
    cmd = [sys.executable, "-m", "piibench.run", "--dataset", dataset, "--variant", variant,
           "--pipeline", pipeline, "--model", model]
    for k, v in flags.items():
        cmd += [f"--{k.replace('_', '-')}", str(v)]
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).stdout.strip().splitlines()
    errs = sum(l.startswith("  !") for l in out)
    print(f"[{time.strftime('%H:%M:%S')}] {model:14} {dataset} {variant:9} {pipeline:8} -> "
          f"{out[-1] if out else 'no output'}{f'  ({errs} errors)' if errs else ''}", flush=True)


def wait_for_ocr(dataset: str, variant: str, n: int) -> None:
    """ocr_llm arms reuse the OCR cache written by the baseline pass; wait until it is there."""
    d = ROOT / "outputs" / "ocr" / dataset / variant
    f = ROOT / "data" / "processed" / dataset / variant / "samples.jsonl"
    n = min(n, sum(1 for _ in open(f, encoding="utf-8")))
    while len(list(d.glob("*.json"))) < n:
        time.sleep(30)


def baselines(study: dict) -> None:
    for ds in study["datasets"]:
        variants = sorted({v for v, _ in study["arms"]}, key=lambda v: v != "scan")
        if has_text(ds, variants[0]):
            run(ds, variants[0], "regex")
            run(ds, variants[0], "gliner")
        for variant in variants:
            run(ds, variant, "ocr_regex")
            run(ds, variant, "ocr_gliner")
            run(ds, variant, "presidio", workers=4)


def study_run(study: dict, models: list[str], token_cap: int) -> None:
    for model in models:
        cfg = study["models"][model]
        datasets = cfg.get("datasets", study["datasets"])
        start_tokens = usage(model, datasets, study["arms"])[1]
        stop = False
        for sweep in (1, 2):  # second sweep retries calls that failed (rate limits, timeouts)
            for variant, pipeline in study["arms"]:
                for ds in datasets:
                    if pipeline == "text" and not has_text(ds, variant):
                        continue
                    cost, tokens = usage(model, datasets, study["arms"])
                    flags = {"limit": cfg["docs"], "workers": cfg["workers"]}
                    if cfg["usd"]:
                        left = cfg["usd"] - cost
                        if left <= 0.01:
                            print(f"{model}: USD cap ${cfg['usd']} reached, stopping", flush=True)
                            stop = True
                            break
                        flags["max_cost"] = round(left, 4)
                    if token_cap:
                        left = token_cap - (tokens - start_tokens)
                        if left <= 5000:
                            print(f"{model}: token cap {token_cap:,} reached, stopping", flush=True)
                            stop = True
                            break
                        flags["token_budget"] = left
                    if pipeline == "ocr_llm":
                        wait_for_ocr(ds, variant, cfg["docs"])
                    run(ds, variant, pipeline, model, **flags)
                if stop:
                    break
            if stop:
                break
        cost, tokens = usage(model, datasets, study["arms"])
        print(f"== {model} done: ${cost:.3f}, {tokens:,} tokens on record", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=[])
    ap.add_argument("--token-cap", type=int, default=0, help="max tokens per model in this invocation")
    ap.add_argument("--baselines", action="store_true")
    ap.add_argument("--study", choices=sorted(STUDIES), default="main")
    a = ap.parse_args()
    if a.baselines:
        baselines(STUDIES[a.study])
    study_run(STUDIES[a.study], a.models, a.token_cap)
