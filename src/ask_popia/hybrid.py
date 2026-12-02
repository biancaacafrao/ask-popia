"""Hybrid search: combine BM25 (exact words) and embeddings (meaning) with reciprocal rank fusion.

Run from the project root: uv run python -m ask_popia.hybrid

Reciprocal rank fusion (RRF) ignores the two methods' scores, which are on different scales,
and uses only rank positions:

    hybrid score(chunk) = 1 / (RRF_K + rank in BM25) + 1 / (RRF_K + rank in embeddings)

A chunk ranked well by both methods rises to the top; a chunk ranked well by just one still
gets that method's contribution; a chunk missing from a ranking gets nothing from it.
"""
from ask_popia import embeddings, retriever
from ask_popia.utils import describe, one_per_section

RRF_K = 60  # standard constant from the RRF paper; stops rank 1 dominating everything
BM25_STEM = False  # stemming off: it scored lower hit@5 on its own (experiment 5)
# Weighted RRF: embeddings get 3x the say of BM25. Picked by a sweep over 1, 1.5, 2, 3, 4
# (experiment 8, docs/results.md): 3 and 4 tied for best; 3 is the smaller change.
# Note: chosen on the same 32 eval questions, so real-world performance may be a bit lower.
BM25_WEIGHT = 1.0
EMBEDDING_WEIGHT = 3.0


def chunk_key(chunk):
    """Identifies the same chunk in both rankings. (section, term) is unique for every chunk."""
    return (chunk["section"], chunk["term"])


def rrf(rankings, weights=None, rrf_k=RRF_K):
    """Fuse several rankings of (score, chunk) pairs (best first) into one, best first.

    weights: one number per ranking; each ranking contributes weight / (rrf_k + rank).
    Defaults to 1 for every ranking (plain RRF).
    """
    weights = weights or [1] * len(rankings)
    totals = {}  # chunk key -> fused score
    chunk_for = {}  # chunk key -> chunk
    for ranking, weight in zip(rankings, weights):
        for rank, (_score, chunk) in enumerate(ranking, start=1):
            key = chunk_key(chunk)
            totals[key] = totals.get(key, 0) + weight / (rrf_k + rank)
            chunk_for[key] = chunk
    fused = sorted(totals.items(), key=lambda item: item[1], reverse=True)
    return [(score, chunk_for[key]) for key, score in fused]


def search(query, k=5, bm25_weight=BM25_WEIGHT, embedding_weight=EMBEDDING_WEIGHT):
    """Return up to k (score, chunk) pairs, best first, one per section. Score = fused RRF score.

    bm25_weight / embedding_weight: how much say each method gets. Pass 1 and 1 for
    plain RRF (experiment 7).
    """
    n = len(retriever.chunks)
    # Full rankings, with duplicate sections still in: remove duplicates only after fusing,
    # so one method's choice of section 1 definition chunk can't hide the other's.
    bm25_ranking = retriever.search(query, k=n, one_per_section=False, stem=BM25_STEM)
    embedding_ranking = embeddings.search(query, k=n, one_per_section=False)
    fused = rrf([bm25_ranking, embedding_ranking], weights=[bm25_weight, embedding_weight])
    return one_per_section(fused, k)


def main():
    questions = [
        "What must I do after a data breach?",                          # expect 22 (embeddings found it)
        "How can I find out what information a company holds about me?",  # expect 23 (BM25 found it)
        "What does section 72 say?",                                    # expect 72 (exact reference)
    ]
    for question in questions:
        print(f"\nQ: {question}")
        for score, chunk in search(question):
            print(f"  {score:.4f}  {describe(chunk)}")


if __name__ == "__main__":
    main()
