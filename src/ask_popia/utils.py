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
