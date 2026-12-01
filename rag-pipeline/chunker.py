import json
import re

OUT_DIR = 'data/cleaned/popia-act-4-of-2013.chunks.jsonl'
IN_DIR = 'data/cleaned/popia-act-4-of-2013.units.jsonl'

def read_jsonl(file_path):
  with open(file_path, "r", encoding="utf-8") as f:
    for line in f:
      if line.strip():  # Skip empty lines
        yield json.loads(line)

SECTION_START = re.compile(r"^(\d+)\.\s*(?=[A-Z(])")

def section_number(unit):
  """The section number if this unit starts a section, else None."""
  match = SECTION_START.match(unit["text"])
  return int(match.group(1)) if match else None


# Whole-line matches only, so body text like "Part A of Chapter 3 ..." can't trigger them.
CHAPTER_HEADING = re.compile(r"^CHAPTER \d+$")
PART_HEADING = re.compile(r"^Part [A-Z]$")
CONDITION_HEADING = re.compile(r"^Condition \d+$")  # only in Chapter 3, Part A


def new_chunk(section, title, page, chapter=None, part=None, condition=None):
  return {
    "title": title,
    "chapter": chapter,
    "part": part,
    "condition": condition,
    "section": section,
    "page_start": page,
    "page_end": page,
    "texts": [],      # unit texts; joined into "text" at the end (hint 4)
  }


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

    current_chunk["texts"].append(text)
    current_chunk["page_end"] = unit["page_end"]

  chunks.append(current_chunk)  # don't forget the last one

  for chunk in chunks:
    texts = chunk.pop("texts")
    if chunk["section"] is not None:
      # Replace the bare title line with a context line, so searches for the section
      # number or the condition name match this chunk too, e.g.
      # "Section 19 — Security measures on integrity and confidentiality of personal information (Condition 7 — Security Safeguards)"
      texts[0] = context_line(chunk)
    chunk["text"] = "\n".join(texts)
  return chunks


def context_line(chunk):
  line = f"Section {chunk['section']} — {chunk['title']}"
  if chunk["condition"]:
    line += f" ({chunk['condition']})"
  return line


def main():
  chunks = create_chunks()

  with open(OUT_DIR, "w", encoding="utf-8") as f:
    for chunk in chunks:
      f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

  sections = [c["section"] for c in chunks if c["section"] is not None]
  print(f"{len(chunks)} chunks ({len(sections)} sections, in order 1..115: {sections == list(range(1, 116))})")
  print(f"wrote {OUT_DIR}")

  section_45 = next(c for c in chunks if c["section"] == 45)
  print(f"\n--- section 45 (pages {section_45['page_start']}-{section_45['page_end']}) ---")
  print(section_45["text"])


if __name__ == "__main__":
  main()
