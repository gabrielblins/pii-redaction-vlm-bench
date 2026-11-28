"""Inline PII markup -> plain text + character spans (no third-party deps)."""
from __future__ import annotations

import re

MARK = re.compile(r"\[\[([A-Z_]+)(?::([a-z_]+))?\|(.*?)\]\]")
STYLES = [("## ", "h2"), ("# ", "h1"), ("| ", "mono"), ("> ", "left"), ("< ", "right")]


def parse(lines: list[str]) -> tuple[list[tuple[str, str, int]], str, list[dict]]:
    """-> [(style, plain_line, global_offset)], full plain text, entities with spans."""
    parsed, entities, offset = [], [], 0
    for raw in lines:
        style = "body"
        for prefix, name in STYLES:
            if raw.startswith(prefix):
                raw, style = raw[len(prefix):], name
                break
        plain, last = "", 0
        for m in MARK.finditer(raw):
            plain += raw[last:m.start()]
            start = offset + len(plain)
            plain += m.group(3)
            entities.append({"type": m.group(1), "subtype": m.group(2) or "", "text": m.group(3),
                             "span": [start, start + len(m.group(3))]})
            last = m.end()
        plain += raw[last:]
        parsed.append((style, plain, offset))
        offset += len(plain) + 1  # "\n"
    return parsed, "\n".join(p for _, p, _ in parsed), entities
