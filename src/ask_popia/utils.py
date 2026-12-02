"""Shared helpers used across the pipeline steps."""
import json


def read_jsonl(file_path):
    """Yield one record per non-empty line of a JSONL file."""
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():  # skip empty lines
                yield json.loads(line)


def write_jsonl(file_path, records):
    """Write records to a JSONL file, one per line. Keeps non-ASCII characters (‘‘ — ’) readable."""
    with open(file_path, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

def one_per_section(ranked, k):
    """Keep the best (score, chunk) per section, up to k results. `ranked` must be best first."""
    results = []
    seen_sections = set()
    for score, chunk in ranked:  # best first, so the first chunk kept per section is its best one
        if chunk["section"] in seen_sections:
            continue
        seen_sections.add(chunk["section"])
        results.append((score, chunk))
        if len(results) == k:
            break
    return results

def describe(chunk):
    pages = chunk["page_start"] if chunk["page_start"] == chunk["page_end"] else f"{chunk['page_start']}-{chunk['page_end']}"
    section = f"s{chunk['section']}" if chunk["section"] is not None else "preamble"
    return f"{section:>8}  {chunk['title'][:70]}  (p.{pages})"