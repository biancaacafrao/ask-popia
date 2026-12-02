"""Embedding (semantic) search over the POPIA chunks, using fastembed.

Run from the project root: uv run python -m ask_popia.embeddings
(re-creates the embeddings and runs a few example questions)
"""
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

from ask_popia.utils import describe, one_per_section as fn_one_per_section, read_jsonl

CHUNKS_PATH = "data/cleaned/popia-act-4-of-2013.chunks.jsonl"
MODEL_NAME = "BAAI/bge-small-en-v1.5"
OUT_PATH = "data/cleaned/popia-act-4-of-2013.embeddings.npy"

chunks = list(read_jsonl(CHUNKS_PATH))
model = TextEmbedding(MODEL_NAME)


def create_embeddings(chunks):
    """Embed every chunk's text, save the matrix to OUT_PATH and return it. Row i belongs to chunks[i]."""
    text_list = [chunk["text"] for chunk in chunks]
    text_embeddings = list(model.passage_embed(text_list))
    numpy_matrix = np.array(text_embeddings)
    np.save(OUT_PATH, numpy_matrix)
    return numpy_matrix


# Module level, so it's ready when evaluate.py imports search() (main() doesn't run on import).
# Load the saved embeddings, or create them on a fresh clone where the file doesn't exist yet.
matrix = np.load(OUT_PATH) if Path(OUT_PATH).exists() else create_embeddings(chunks)
assert len(matrix) == len(chunks), "embeddings are out of date: re-run ask_popia.embeddings"


def search(query, k=5, one_per_section=True):
    """Return up to k (score, chunk) pairs, best first. Score = cosine similarity.

    one_per_section: keep only the best chunk from each section. Pass False to get
    every chunk (hybrid search fuses the full rankings, then removes duplicates itself).
    """
    query_vector = list(model.query_embed(query))[0]
    scores = matrix @ query_vector  # vectors are normalised, so dot product = cosine similarity
    order = np.argsort(scores)[::-1]  # argsort is low to high; reverse for best first
    ranked = [(float(scores[position]), chunks[position]) for position in order]
    if not one_per_section:
        return ranked[:k]
    return fn_one_per_section(ranked, k)


def main():
    global matrix
    matrix = create_embeddings(chunks)  # running this file = regenerate the embeddings
    print(f"embeddings: {matrix.shape}")

    questions = [
        "What must I do after a data breach?",                 # expect 22
        "Can I sue a company for misusing my information?",    # expect 99
        "Do my service providers have to protect the customer data I give them?",  # expect 20, 21
    ]
    for question in questions:
        print(f"\nQ: {question}")
        for score, chunk in search(question):
            print(f"  {score:5.2f}  {describe(chunk)}")


if __name__ == "__main__":
    main()
