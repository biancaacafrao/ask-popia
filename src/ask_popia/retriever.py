# BM25 keyword search over the POPIA chunks, using bm25s: https://bm25s.github.io/
import bm25s

from ask_popia.utils import read_jsonl
from bm25s.stopwords import STOPWORDS_EN
import Stemmer

CHUNKS_PATH = "data/cleaned/popia-act-4-of-2013.chunks.jsonl"
STOPWORDS = "en"  # same setting for the corpus and the questions
QUERY_STOPWORDS = list(STOPWORDS_EN) + ["what", "how", "when", "can", "do", "does", "must", "i", "my"]

stemmer = Stemmer.Stemmer("english")
chunks = list(read_jsonl(CHUNKS_PATH))

# Index the chunk texts. No corpus= argument, so retrieve() returns positions in
# `chunks`, and we can look up the full chunk (with its metadata) ourselves.
corpus_tokens = bm25s.tokenize([chunk["text"] for chunk in chunks], stopwords=STOPWORDS, show_progress=False)
retriever = bm25s.BM25()
retriever.index(corpus_tokens, show_progress=False)

# Stemmed retriever: the same chunks, indexed with stemmed tokens ("collected" -> "collect").
# A stemmed query must be searched against this index, never the unstemmed one.
stemmed_corpus_tokens = bm25s.tokenize([chunk["text"] for chunk in chunks], stopwords=STOPWORDS, show_progress=False, stemmer=stemmer)
stemmed_retriever = bm25s.BM25()
stemmed_retriever.index(stemmed_corpus_tokens, show_progress=False)

def search(query, k=5, stopwords=QUERY_STOPWORDS, one_per_section=True, stem=True):
    """Return up to k (score, chunk) pairs, best first. Chunks with no matching words are left out.

    stopwords: removed from the query. Defaults to the list with question words;
    pass stopwords=STOPWORDS to reproduce the baseline (experiment 1).
    one_per_section: keep only the best-scoring chunk from each section, so the many
    section 1 definition chunks can't fill the top k. Pass False to reproduce experiment 3.
    stem: stem the query and search the stemmed index (experiment 5). Pass False to
    reproduce experiment 4 (unstemmed query and index).
    """
    query_stemmer = stemmer if stem else None
    query_tokens = bm25s.tokenize(query, stopwords=stopwords, show_progress=False, stemmer=query_stemmer)
    # Rank every chunk: if we only asked for k and then dropped duplicates, we'd end up with fewer than k.
    positions, scores = stemmed_retriever.retrieve(query_tokens, k=len(chunks), show_progress=False) if stem else retriever.retrieve(query_tokens, k=len(chunks), show_progress=False)
    # Both arrays are 2D (one row per question); we only asked one question.
    ranked = [
        (float(score), chunks[position])
        for position, score in zip(positions[0], scores[0])
        if score > 0
    ]
    if not one_per_section:
        return ranked[:k]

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


def main():
    questions = [
        "Can I send marketing emails without consent?",       # expect 69
        "What must I do after a data breach?",                 # expect 22
        "Can I process a child's personal information?",      # expect 34-35
    ]
    for question in questions:
        print(f"\nQ: {question}")
        results = search(question)
        if not results:
            print("   no matches")
        for score, chunk in results:
            print(f"  {score:5.2f}  {describe(chunk)}")


if __name__ == "__main__":
    main()
