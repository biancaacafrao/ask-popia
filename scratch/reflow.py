"""Reflow the cleaned pages so each line is one meaningful unit.

Input:  data/cleaned/popia-act-4-of-2013.jsonl        one record per page   {"page", "text"}
Output: data/cleaned/popia-act-4-of-2013.units.jsonl  one record per unit   {"text", "page_start", "page_end"}

A unit is a heading, a section start, a subsection, a paragraph, a definition or a bullet.
Lines that are just the printed page wrapping get joined onto the unit before them.
"""
import json
import re
from pathlib import Path

PAGES_PATH = Path("data/cleaned/popia-act-4-of-2013.jsonl")
UNITS_PATH = Path("data/cleaned/popia-act-4-of-2013.units.jsonl")
PREVIEW_PATH = Path("data/cleaned/popia-act-4-of-2013.units.txt")

# "45. (1) If any member ...". The space is optional because the PDF prints "110.The".
SECTION_START = re.compile(r"^(\d+)\.\s*(?=[A-Z(])")
MARKER = re.compile(r"^(\(\d+\)|\([a-z]{1,4}\)|‘‘|●)")  # "(2)", "(a)", "(iii)", "‘‘record’’", "●"
MARKER_ONLY = re.compile(r"^\([a-z0-9]{1,4}\)$")       # "(b)" alone on its line
STRUCTURE_HEADING = re.compile(r"^(CHAPTER \d+|Part [A-Z]|Condition \d+)$")

# A marker at the start of a line only starts a new unit if the text before it
# finished a unit. Otherwise it's a wrapped cross-reference, e.g. "subsection\n(1) must".
UNIT_ENDINGS = (".", ";", ":", "—", ",", " or", " and")


def load_lines():
    """All lines of the document, in order, each tagged with its Gazette page."""
    lines = []
    with open(PAGES_PATH, encoding="utf-8") as f:
        for record in map(json.loads, f):
            for text in record["text"].splitlines():
                if text.strip():
                    lines.append({"text": text.strip(), "page": record["page"]})
    return lines


def find_headings(lines):
    """Indexes of lines that are headings. Returns (heading indexes, section numbers found)."""
    headings = set()
    sections = []
    expected_section = 1
    for i, line in enumerate(lines):
        text = line["text"]
        match = SECTION_START.match(text)
        # Only accept the next section number in sequence, so a wrapped line
        # that happens to start with e.g. "2000. " isn't mistaken for a section.
        if match and int(match.group(1)) == expected_section:
            sections.append(expected_section)
            expected_section += 1
            headings.add(i - 1)  # the section title sits on the line before
        if STRUCTURE_HEADING.match(text):
            headings.add(i)
            headings.add(i + 1)  # its title: "CHAPTER 3" / "CONDITIONS FOR ...", "Condition 1" / "Accountability"
        elif text.isupper() and not MARKER.match(text):
            headings.add(i)  # e.g. "ACT", "PREAMBLE", "RECOGNISING THAT—"
    return headings, sections


def starts_new_unit(text, previous_text, is_heading, previous_is_heading):
    if is_heading or previous_is_heading or previous_text is None:
        return True
    if SECTION_START.match(text):
        return True
    if MARKER.match(text):
        return previous_text.endswith(UNIT_ENDINGS)
    return False


def join(previous, text):
    # A word split across a page break: "informa-" + "tion ..."
    if re.search(r"[a-z]-$", previous) and text[:1].islower():
        return previous[:-1] + text
    return previous + " " + text


def reflow(lines):
    headings, sections = find_headings(lines)
    units = []
    join_next = False  # set after a marker-only line like "(b)"
    for i, line in enumerate(lines):
        text = line["text"]
        previous = units[-1] if units else None
        new_unit = starts_new_unit(
            text,
            previous["text"] if previous else None,
            i in headings,
            (i - 1) in headings,
        )
        if previous and (join_next or not new_unit):
            previous["text"] = join(previous["text"], text)
            previous["page_end"] = line["page"]
        else:
            units.append({"text": text, "page_start": line["page"], "page_end": line["page"]})
        join_next = bool(MARKER_ONLY.match(text))
    return units, sections


def main():
    lines = load_lines()
    units, sections = reflow(lines)

    with open(UNITS_PATH, "w", encoding="utf-8") as f:
        for unit in units:
            f.write(json.dumps(unit, ensure_ascii=False) + "\n")

    with open(PREVIEW_PATH, "w", encoding="utf-8") as f:
        for unit in units:
            pages = unit["page_start"] if unit["page_start"] == unit["page_end"] else f"{unit['page_start']}-{unit['page_end']}"
            f.write(f"[p{pages}] {unit['text']}\n")

    print(f"{len(lines)} lines -> {len(units)} units")
    print(f"sections found: {len(sections)} (expected 115, in order 1..115: {sections == list(range(1, 116))})")
    print(f"wrote {UNITS_PATH} (preview: {PREVIEW_PATH})")


if __name__ == "__main__":
    main()
