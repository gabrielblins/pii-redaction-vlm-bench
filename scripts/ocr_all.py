#!/usr/bin/env python3
"""OCR every image of the processed datasets into outputs/ocr (word-level boxes).

  python scripts/ocr_all.py [--procs 7] [--datasets synth_pt synth_en hyperbots bid webpii]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("PIIBENCH_OCR_THREADS", "2")
sys.path.insert(0, str(ROOT))


def job(args: tuple[str, str]) -> int:
    from piibench.ocr import ocr_words
    image, cache = args
    return len(ocr_words(image, cache))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=7)
    ap.add_argument("--datasets", nargs="*", default=["synth_pt", "synth_en"])
    a = ap.parse_args()
    jobs = []
    for ds in a.datasets:
        for d in sorted(p for p in (ROOT / "data" / "processed" / ds).iterdir() if (p / "samples.jsonl").exists()):
            variant = d.name
            for line in open(d / "samples.jsonl", encoding="utf-8"):
                s = json.loads(line)
                cache = ROOT / "outputs" / "ocr" / ds / variant / f"{s['id']}.json"
                if not cache.exists():
                    jobs.append((str(d / s["image"]), str(cache)))
    print(f"{len(jobs)} images to OCR", flush=True)
    with Pool(a.procs) as pool:
        for i, _ in enumerate(pool.imap_unordered(job, jobs), 1):
            if i % 100 == 0 or i == len(jobs):
                print(f"  {i}/{len(jobs)}", flush=True)
