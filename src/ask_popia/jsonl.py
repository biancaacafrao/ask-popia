"""Shared helpers for reading and writing the pipeline's JSONL files."""
import json


def read_jsonl(file_path):
    """Yield one record per non-empty line of a JSONL file."""
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():  # skip empty lines
                yield json.loads(line)
