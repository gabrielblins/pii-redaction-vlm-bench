#!/usr/bin/env python3
"""Screening for the systematic review (stdlib only).

Stage 1 (automatic): keep harvested records whose title+abstract contain at
least two privacy terms AND at least two visual-modality terms, and whose title
carries a privacy/protection term. Everything else is excluded with reason "S1".
The rule was calibrated against 33 known relevant papers found by an independent
manual search (see REVIEW.md): the first, stricter version dropped 7 of them.

Stage 2 (manual, title+abstract): decisions live in DECISIONS below so the
whole screening is versioned and re-runnable. Categories:
  C1  VLM/MLLM used to detect, localise or redact PII in visual input   (core)
  C2  benchmarks of VLM privacy awareness / PII leakage on visual input (context)
  C3  PII redaction in document / medical images without VLMs           (baselines)
Exclusion reasons:
  E1 privacy of the model itself (unlearning, membership inference, FL, DP, model-internal mitigation)
  E2 text-only (kept separately as the text reference arm, not part of the visual corpus)
  E3 not about PII/visual privacy protection (keyword coincidence)
  E4 other modality or application (video analytics, AR, comms, 3D, audio)

Usage: python3 review/screen.py  ->  review/data/screening.csv + PRISMA-style counts
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parent / "data"

PRIV = re.compile(r"redact|anonymi[sz]|de-?identif|obfuscat|pii (detection|recognition|extraction|leak)|"
                  r"sensitive (information|data|content|field|region)|private (information|content|attribute|object)|"
                  r"personally identifiable|\bpii\b|privacy|private|\bphi\b|protected health|"
                  r"personal (information|data)|leak", re.I)
VIS = re.compile(r"image|document|screenshot|visual|ocr|scanned|vision|multimodal|pixel|dicom|\bgui\b", re.I)
TITLE = re.compile(r"privacy|private|redact|anonymi[sz]|de-?identif|obfuscat|\bpii\b|sensitive|personally identifiable|"
                   r"\bphi\b|personal|leak|protect", re.I)

# arXiv id -> (category or exclusion code). Records that pass stage 1 and are
# not listed here default to E3 after manual check of the title.
DECISIONS = {
    # C1 -- VLMs as visual PII detectors / redactors, and systems that redact before a VLM sees the image
    "2609.02207": "C1", "2606.09132": "C1", "2603.17357": "C1", "2609.13873": "C1", "2602.10139": "C1",
    "2605.28646": "C1", "2603.27817": "C1", "2608.14724": "C1", "2508.09245": "C1", "2603.13978": "C1",
    "2606.07175": "C1", "2611.32302": "C1", "2608.21133": "C1", "2603.28605": "C1", "2511.18272": "C1",
    "2501.09552": "C1",
    # C2 -- privacy awareness / leakage benchmarks for VLMs on visual input
    "2603.13385": "C2", "2601.05739": "C2", "2511.16940": "C2", "2604.09695": "C2", "2605.05340": "C2",
    "2405.17423": "C2", "2412.19496": "C2", "2509.23827": "C2", "2603.21573": "C2", "2511.03248": "C2",
    "2408.01228": "C2", "2606.09125": "C2", "2602.07931": "C2", "2404.10618": "C2",
    "2505.19139": "C2", "2504.19373": "C2", "2407.04952": "C2", "2608.12911": "C2", "2511.22441": "C2",
    "2506.23481": "C2", "2610.27323": "C2", "2608.28691": "C2", "2611.13997": "C2", "2606.07595": "C2",
    "2510.09253": "C2", "2310.02224": "C2", "2601.03926": "C2", "2407.08707": "C2", "2508.19493": "C2",
    # C3 -- document / medical image redaction without VLMs
    "2501.07334": "C3", "2511.15744": "C3", "2507.23608": "C3", "2507.23736": "C3", "2509.00437": "C3",
    "2508.07538": "C3", "2508.02177": "C3", "2508.01889": "C3", "2312.10108": "C3", "2411.03730": "C3",
    "2208.10270": "C3", "2410.12402": "C3", "2604.07128": "C3", "2303.10473": "C3", "2504.20657": "C3",
    # exclusions decided on title+abstract
    "2611.28135": "E1", "2611.10528": "E1", "2611.09939": "E1", "2609.15671": "E1", "2608.01020": "E1",
    "2607.04484": "E1", "2607.02897": "E1", "2606.07171": "E1", "2603.23925": "E1", "2603.12598": "E1",
    "2512.07166": "E1", "2511.20710": "E1", "2509.25525": "E1", "2505.13957": "E1", "2505.05130": "E1",
    "2505.03519": "E1", "2505.01456": "E1", "2503.01208": "E1", "2403.02506": "E1", "2310.08320": "E1",
    "2610.25155": "E2", "2609.00958": "E2", "2608.12675": "E2", "2608.14693": "E2", "2605.10211": "E2",
    "2604.05793": "E2", "2601.09756": "E2", "2510.19346": "E2", "2406.13947": "E2", "2503.03888": "E2",
    "2611.10578": "E4", "2610.36168": "E4", "2610.32073": "E4", "2610.20055": "E4", "2608.21773": "E4",
    "2604.22805": "E4", "2602.10154": "E4", "2509.08142": "E4", "2508.13914": "E4", "2508.00321": "E4",
    "2507.10016": "E4", "2506.15854": "E4", "2211.06103": "E4", "2207.03056": "E4", "2409.18674": "E4",
    "2602.21826": "E3", "2504.07761": "E3",
    "2508.07658": "E4",
    # added when stage 1 was broadened
    "2611.21955": "E1", "2610.36379": "E1", "2610.32079": "E1", "2609.09591": "E1", "2608.09907": "E1",
    "2606.14783": "E1", "2603.13728": "E1", "2603.04894": "E1", "2511.00269": "E1", "2508.15036": "E1",
    "2506.07077": "E1", "2501.13904": "E1", "2410.22108": "E1",
    "2606.27559": "E2",
    "2611.33649": "E3", "2611.06259": "E3", "2604.19541": "E3", "2511.01449": "E3", "2410.18666": "E3",
    # adversarial-perturbation "cloaking" of images against VLMs: protection without detection/redaction
    "2611.26936": "E4", "2607.10329": "E4", "2508.03209": "E4", "2506.15201": "E4", "2511.13248": "E4",
    "2610.08414": "E4", "2609.34220": "E4", "2604.11259": "E4", "2601.17050": "E4", "2502.14780": "E4",
}
# Relevant harvested records that stage 1 still drops; recovered by hand / via the manual search.
RESCUED = {"2611.32302", "2601.03926", "2407.08707", "2508.19493"}


def main() -> None:
    rows = list(csv.DictReader(open(DATA / "arxiv_dedup.csv", encoding="utf-8")))
    out, counts = [], Counter()
    for r in rows:
        blob = r["title"] + " " + r["abstract"]
        s1 = len(PRIV.findall(blob)) >= 2 and len(VIS.findall(blob)) >= 2 and bool(TITLE.search(r["title"]))
        if r["arxiv_id"] in RESCUED:
            s1 = True
        decision = DECISIONS.get(r["arxiv_id"], "E3") if s1 else "S1"
        counts[decision] += 1
        out.append({"arxiv_id": r["arxiv_id"], "published": r["published"], "first_author": r["first_author"],
                    "title": r["title"], "url": r["url"], "queries": r["queries"],
                    "stage1_pass": int(s1), "decision": decision})
    out.sort(key=lambda r: (r["decision"], r["published"]))
    with open(DATA / "screening.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    s1_pass = sum(r["stage1_pass"] for r in out)
    included = sum(counts[c] for c in ("C1", "C2", "C3"))
    summary = {"identified_unique": len(rows), "excluded_stage1": counts["S1"], "screened_stage2": s1_pass,
               "excluded_stage2": {k: counts[k] for k in ("E1", "E2", "E3", "E4")},
               "included": {"C1": counts["C1"], "C2": counts["C2"], "C3": counts["C3"], "total": included}}
    (DATA / "prisma_counts.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    unlisted = [r for r in out if r["stage1_pass"] and r["arxiv_id"] not in DECISIONS]
    if unlisted:
        print(f"\n{len(unlisted)} stage-1 records without an explicit decision (defaulted to E3):")
        for r in unlisted:
            print("  ", r["arxiv_id"], r["title"][:100])


if __name__ == "__main__":
    main()
