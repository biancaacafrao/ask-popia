"""Clean the POPIA Act PDF into one JSON record per page.

Rules come from docs/document-findings.md and were verified with scratch/page_checker.py.

Run from the project root: uv run python -m ask_popia.page_cleaner
"""
import json
import re
from pathlib import Path

import pymupdf

RAW_PATH = Path("data/raw/popia-act-4-of-2013.pdf")
OUT_DIR = Path("data/cleaned")
JSONL_PATH = OUT_DIR / "popia-act-4-of-2013.jsonl"
PREVIEW_PATH = OUT_DIR / "popia-act-4-of-2013.txt"  # human-readable, for checking only

HEADER_LINE_COUNT = 5

# File page indexes to keep: page 1 (long title + preamble) and 6–54 (the Act),
# skipping 9 (Afrikaans). 0 is the cover, 2–5 the table of contents, 55+ the Schedule.
PAGES_TO_KEEP = [1] + [i for i in range(6, 55) if i != 9]

# Where the real content starts on pages that have extra text before it.
START_MARKERS = {
    1: "ACT",        # skip the "GENERAL EXPLANATORY NOTE"
    6: "CHAPTER 1",  # skip the end of the table of contents
}

LIGATURES = {"ﬁ": "fi", "ﬂ": "fl"}


def strip_header(lines):
    """Return (gazette page number, lines without the 5 header lines)."""
    page_number = int(lines[0].strip())
    return page_number, lines[HEADER_LINE_COUNT:]


def strip_footer(lines):
    """Remove the trailing block of number-only lines (page number + margin line numbers)."""
    count = 0
    for line in reversed(lines):
        if not line.strip().isdigit():
            break
        count += 1
    # Not lines[:-count]: when count is 0 (page 1), that would return an empty list.
    return lines[:len(lines) - count]


def start_at(lines, marker):
    """Drop everything before the first line that is exactly `marker`."""
    for index, line in enumerate(lines):
        if line.strip() == marker:
            return lines[index:]
    raise ValueError(f"start marker {marker!r} not found")


def normalise(text):
    for ligature, replacement in LIGATURES.items():
        text = text.replace(ligature, replacement)
    # Rejoin words split across lines: "administra-\ntive functions" -> "administrative\nfunctions".
    # Only when a lowercase letter follows the hyphen, so dashes like "—" are left alone.
    text = re.sub(r"([a-z])-\n([a-z]+)[ \t]*\n?", r"\1\2\n", text)
    return text


def clean_page(page):
    lines = page.get_text().splitlines()
    page_number, lines = strip_header(lines)
    lines = strip_footer(lines)
    if page.number in START_MARKERS:
        lines = start_at(lines, START_MARKERS[page.number])
    lines = [line.rstrip() for line in lines]
    text = normalise("\n".join(lines))
    return {"page": page_number, "text": text}


def main():
    doc = pymupdf.open(RAW_PATH)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    records = [clean_page(doc[i]) for i in PAGES_TO_KEEP]

    with open(JSONL_PATH, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    with open(PREVIEW_PATH, "w", encoding="utf-8") as f:
        for record in records:
            f.write(f"=== PAGE {record['page']} ===\n{record['text']}\n\n")

    print(f"Wrote {len(records)} pages to {JSONL_PATH} (preview: {PREVIEW_PATH})")


if __name__ == "__main__":
    main()
