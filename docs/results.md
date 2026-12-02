# Results

Retrieval experiments, newest at the bottom. Measured with `uv run python -m ask_popia.evaluate`.

## Setup

- Corpus: POPIA Act only (as enacted, 2013)
- Chunks: 116 (1 per section + preamble), each starting with a context line (`Section N — Title (Condition …)`)
- Eval set: 32 questions in `data/eval/questions.jsonl` (21 everyday, 8 Act wording, 2 definition, 1 reference)
- Metrics: hit@1, hit@5, MRR (a hit = any expected section found)

## Summary

| # | Experiment | hit@1 | hit@5 | MRR |
|---|---|---|---|---|
| 1 | BM25 baseline | 38% | 66% | 0.50 |

## 1. BM25 baseline (2 Dec 2026)

`bm25s`, English stopwords, no stemming, k=5.

| Type | hit@1 | hit@5 | MRR |
|---|---|---|---|
| Act wording (8) | 62% | 88% | 0.73 |
| Everyday (21) | 33% | 57% | 0.45 |
| Definition (2) | 0% | 50% | 0.18 |
| Reference (1) | 0% | 100% | 0.25 |

Findings:
- Works well when the question uses the Act's words; weak on everyday language.
- **Question-word noise:** `what`, `do`, `must` survive the stopword list. "what" appears in only 1 chunk (s88), so it gets a huge weight: s88 ranks first for #2 and #13.
- **Near misses (rank 6–8):** #5, #17, #21, #22, #30.
- **Vocabulary mismatch** (keyword search can't fix): "data breach" vs "security compromise" (#2), "service providers" vs "operator" (#20), "sue" vs "civil remedies" (#25, never returned), "based outside South Africa" vs "not domiciled in the Republic" (#32).

## Next

- Remove question words from queries
- Stemming
- Embeddings / hybrid search
