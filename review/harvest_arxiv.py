#!/usr/bin/env python3
"""Reproducible literature harvest for the systematic review (stdlib only).

Runs every query in QUERIES against the arXiv API, de-duplicates by arXiv id,
and writes:
  review/data/arxiv_raw.csv      one row per (query, paper) hit
  review/data/arxiv_dedup.csv    one row per paper, with screening columns
  review/data/search_log.json    query string, date, total hits per query

Usage:  python3 review/harvest_arxiv.py [--max-per-query 300]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

API = "https://export.arxiv.org/api/query"
NS = {"a": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/"}
DATE_FROM, DATE_TO = "202201010000", "202612312359"

# Concept blocks (searched in title+abstract via the `all:` free-text field is
# too noisy, so we restrict to abs: / ti:).
PII = ['"PII"', '"personally identifiable"', '"personal information"',
       '"sensitive information"', '"de-identification"', "deidentification",
       "anonymization", "redaction", '"privacy-sensitive"']
VLM = ['"vision-language"', '"vision language model"', "VLM", "VLMs", "MLLM", "MLLMs",
       '"multimodal large language"', '"multimodal LLM"', '"large multimodal model"']
VIS = ["image", "images", "screenshot", "screenshots", '"scanned"', '"document image"',
       "OCR", "visual"]
DOC = ['"document image"', '"scanned document"', '"scanned documents"', "OCR",
       '"identity document"', '"ID card"', '"document understanding"', "DICOM"]
LLM = ['"large language model"', '"large language models"', "LLM", "LLMs"]


def block(terms: list[str], field: str = "abs") -> str:
    return "(" + " OR ".join(f"{field}:{t}" for t in terms) + ")"


QUERIES = {
    # Q1: core — VLMs x PII/redaction
    "Q1_vlm_x_pii": f"{block(PII)} AND {block(VLM)}",
    # Q2: VLM privacy benchmarks (privacy term must be in the title to stay precise)
    "Q2_vlm_privacy_title": f"(ti:privacy OR ti:private OR ti:PII) AND {block(VLM)} AND {block(VIS)}",
    # Q3: document-image / scanned PII redaction regardless of model family
    "Q3_doc_pii": f"{block(PII)} AND {block(DOC)}",
    # Q4: text-only LLM redaction reference point (title-restricted PII term)
    "Q4_llm_text_pii": f"{block(PII, 'ti')} AND {block(LLM)}",
    # Q5: screenshots / GUI agents
    "Q5_screenshot_privacy": "(abs:screenshot OR abs:screenshots OR abs:GUI) AND (abs:privacy OR abs:PII) "
                             f"AND ({block(VLM)} OR {block(LLM)})",
}


def fetch(query: str, start: int, n: int) -> ET.Element:
    full = f"({query}) AND submittedDate:[{DATE_FROM} TO {DATE_TO}]"
    url = API + "?" + urllib.parse.urlencode(
        {"search_query": full, "start": start, "max_results": n,
         "sortBy": "submittedDate", "sortOrder": "descending"})
    req = urllib.request.Request(url, headers={"User-Agent": "lit-harvest/0.1"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return ET.fromstring(r.read())
        except Exception as e:  # arXiv throttles; back off and retry
            wait = 5 * (attempt + 1)
            print(f"    retry in {wait}s ({e})")
            time.sleep(wait)
    raise RuntimeError(f"arXiv request failed: {url}")


def parse(feed: ET.Element) -> list[dict]:
    rows = []
    for e in feed.findall("a:entry", NS):
        aid = e.findtext("a:id", "", NS).rsplit("/abs/", 1)[-1]
        authors = [a.findtext("a:name", "", NS) for a in e.findall("a:author", NS)]
        rows.append({
            "arxiv_id": re.sub(r"v\d+$", "", aid),
            "title": " ".join(e.findtext("a:title", "", NS).split()),
            "first_author": authors[0] if authors else "",
            "n_authors": len(authors),
            "published": e.findtext("a:published", "", NS)[:10],
            "primary_cat": (e.find("{http://arxiv.org/schemas/atom}primary_category").get("term")
                            if e.find("{http://arxiv.org/schemas/atom}primary_category") is not None else ""),
            "url": f"https://arxiv.org/abs/{re.sub(r'v\d+$', '', aid)}",
            "abstract": " ".join(e.findtext("a:summary", "", NS).split()),
        })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-per-query", type=int, default=300)
    ap.add_argument("--out", default=str(Path(__file__).parent / "data"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    raw, log = [], []
    for name, q in QUERIES.items():
        got, total, start = [], None, 0
        while start < args.max_per_query:
            feed = fetch(q, start, min(100, args.max_per_query - start))
            if total is None:
                total = int(feed.findtext("os:totalResults", "0", NS))
            page = parse(feed)
            if not page:
                break
            got += page
            start += len(page)
            if start >= total:
                break
            time.sleep(3.2)  # arXiv asks for >= 3 s between calls
        print(f"{name}: total={total} retrieved={len(got)}")
        log.append({"query_id": name, "source": "arXiv API", "query": q,
                    "date_range": [DATE_FROM, DATE_TO], "total_hits": total,
                    "retrieved": len(got), "run_at": dt.datetime.now().isoformat(timespec="seconds")})
        raw += [{"query_id": name, **r} for r in got]
        time.sleep(3.2)

    cols = ["query_id", "arxiv_id", "title", "first_author", "n_authors", "published",
            "primary_cat", "url", "abstract"]
    with open(out / "arxiv_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(raw)

    merged: dict[str, dict] = {}
    for r in raw:
        m = merged.setdefault(r["arxiv_id"], {**{k: r[k] for k in cols[1:]}, "queries": []})
        m["queries"].append(r["query_id"])
    dedup = sorted(merged.values(), key=lambda r: r["published"], reverse=True)
    with open(out / "arxiv_dedup.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["arxiv_id", "title", "first_author", "published",
                                          "primary_cat", "url", "queries",
                                          "screen_title_abs", "screen_reason", "abstract"])
        w.writeheader()
        for r in dedup:
            w.writerow({"arxiv_id": r["arxiv_id"], "title": r["title"],
                        "first_author": r["first_author"], "published": r["published"],
                        "primary_cat": r["primary_cat"], "url": r["url"],
                        "queries": ";".join(sorted(set(r["queries"]))),
                        "screen_title_abs": "", "screen_reason": "", "abstract": r["abstract"]})
    (out / "search_log.json").write_text(json.dumps(log, indent=2))
    print(f"raw hits={len(raw)}  unique papers={len(dedup)}  -> {out}")


if __name__ == "__main__":
    main()
