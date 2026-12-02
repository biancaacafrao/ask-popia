import json
import re

from ask_popia.jsonl import read_jsonl

OUT_DIR = 'data/cleaned/popia-act-4-of-2013.chunks.jsonl'
IN_DIR = 'data/cleaned/popia-act-4-of-2013.units.jsonl'

SECTION_START = re.compile(r"^(\d+)\.\s*(?=[A-Z(])")

def section_number(unit):
  """The section number if this unit starts a section, else None."""
  match = SECTION_START.match(unit["text"])
  return int(match.group(1)) if match else None


# Whole-line matches only, so body text like "Part A of Chapter 3 ..." can't trigger them.
CHAPTER_HEADING = re.compile(r"^CHAPTER \d+$")
PART_HEADING = re.compile(r"^Part [A-Z]$")
CONDITION_HEADING = re.compile(r"^Condition \d+$")  # only in Chapter 3, Part A

# A definition in section 1 starts with the term in double single-quotes:
# "‘‘responsible party’’ means a public or private body ..."
DEFINITION_START = re.compile(r"^‘‘(.+?)’’")


def new_chunk(section, title, page, chapter=None, part=None, condition=None, term=None):
  return {
    "title": title,
    "chapter": chapter,
    "part": part,
    "condition": condition,
    "section": section,
    "term": term,     # only set for definition chunks (section 1)
    "page_start": page,
    "page_end": page,
    "units": [],      # {"text", "page_start", "page_end"}; joined into "text" at the end
  }


def split_definitions(chunk):
  """Split the section 1 chunk into one chunk per defined term.

  The units before the first definition (the "Definitions" title and
  "1. In this Act, unless the context indicates otherwise—") are dropped:
  each definition chunk gets its own context line instead.
  """
  definition_chunks = []
  for unit in chunk["units"]:
    match = DEFINITION_START.match(unit["text"])
    if match:
      term = match.group(1)
      definition_chunks.append(new_chunk(
        section=chunk["section"],
        title=f"Definition: {term}",
        page=unit["page_start"],
        chapter=chunk["chapter"],
        part=chunk["part"],
        condition=chunk["condition"],
        term=term,
      ))
    if definition_chunks:  # units before the first definition are skipped
      definition_chunks[-1]["units"].append(unit)
      definition_chunks[-1]["page_end"] = unit["page_end"]
  return definition_chunks


def create_chunks():
  units = list(read_jsonl(IN_DIR))
  chunks = []
  current_chunk = new_chunk(section=None, title="Preamble", page=units[0]["page_start"]) # everything before section 1 (long title + preamble) goes in its own chunk
  expected_section = 1
  current_chapter = None
  current_part = None
  current_condition = None
  skip = set()  # indexes of heading units that become metadata instead of chunk text

  for index, unit in enumerate(units):
    if index in skip:
      continue

    text = unit["text"]
    # A chapter, part or condition heading is followed by its title on the next unit:
    # "CHAPTER 5" + "SUPERVISION", "Part A" + "Information Regulator",
    # "Condition 1" + "Accountability".
    if CHAPTER_HEADING.match(text):
      current_chapter = text + " — " + units[index + 1]["text"]
      current_part = None       # a new chapter starts outside any part...
      current_condition = None  # ...and outside any condition
      skip.update({index, index + 1})
      continue
    if PART_HEADING.match(text):
      current_part = text + " — " + units[index + 1]["text"]
      current_condition = None  # Part B (special personal information) isn't in Condition 8
      skip.update({index, index + 1})
      continue
    if CONDITION_HEADING.match(text):
      current_condition = text + " — " + units[index + 1]["text"]
      skip.update({index, index + 1})
      continue

    is_last = index == len(units) - 1
    next_section = None if is_last else section_number(units[index + 1])

    if next_section == expected_section:
      chunks.append(current_chunk)
      current_chunk = new_chunk(
        section=next_section,
        title=text,
        page=unit["page_start"],
        chapter=current_chapter,
        part=current_part,
        condition=current_condition,
      )
      expected_section += 1

    current_chunk["units"].append(
      {"text": text, "page_start": unit["page_start"], "page_end": unit["page_end"]}
    )
    current_chunk["page_end"] = unit["page_end"]

  chunks.append(current_chunk)  # don't forget the last one

  # Section 1 (Definitions) is one huge chunk; split it into one chunk per defined term.
  split = []
  for chunk in chunks:
    split.extend(split_definitions(chunk) if chunk["section"] == 1 else [chunk])

  for chunk in split:
    texts = [unit["text"] for unit in chunk.pop("units")]
    if chunk["term"] is not None:
      # Definition chunks have no title line, so add the context line in front.
      texts.insert(0, context_line(chunk))
    elif chunk["section"] is not None:
      # Replace the bare title line with a context line, so searches for the section
      # number or the condition name match this chunk too, e.g.
      # "Section 19 — Security measures on integrity and confidentiality of personal information (Condition 7 — Security Safeguards)"
      texts[0] = context_line(chunk)
    chunk["text"] = "\n".join(texts)
  return split


def context_line(chunk):
  if chunk["term"] is not None:
    return f"Section {chunk['section']} — Definition: {chunk['term']}"
  line = f"Section {chunk['section']} — {chunk['title']}"
  if chunk["condition"]:
    line += f" ({chunk['condition']})"
  return line


def main():
  chunks = create_chunks()

  with open(OUT_DIR, "w", encoding="utf-8") as f:
    for chunk in chunks:
      f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

  # Section 1 now has many chunks, so check the distinct sections, in order.
  sections = list(dict.fromkeys(c["section"] for c in chunks if c["section"] is not None))
  definitions = [c for c in chunks if c["term"] is not None]
  print(f"{len(chunks)} chunks ({len(definitions)} definitions; {len(sections)} sections, in order 1..115: {sections == list(range(1, 116))})")
  print(f"wrote {OUT_DIR}")

  section_45 = next(c for c in chunks if c["section"] == 45)
  print(f"\n--- section 45 (pages {section_45['page_start']}-{section_45['page_end']}) ---")
  print(section_45["text"])


if __name__ == "__main__":
  main()
