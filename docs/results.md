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
| 2 | + question words removed from query | 38% | 78% | 0.53 |
| 3 | + s1 split into one chunk per definition | 41% | 75% | 0.55 |
| 4 | + one result per section | 41% | 75% | 0.55 |
| 5 | + stemming (PyStemmer, English) | 44% | 72% | 0.57 |
| 6 | **Embeddings** (bge-small-en-v1.5), instead of BM25 | 47% | **88%** | 0.64 |
| 7 | **Hybrid**: BM25 (no stemming) + embeddings, RRF k=60 | 53% | 84% | 0.69 |
| 8 | **Weighted hybrid**: embeddings weight 3, BM25 weight 1 | **59%** | **91%** | **0.73** |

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

## 2. Question words removed from the query (2 Dec 2026)

Query stopwords = bm25s English list + `what, how, when, can, do, does, must, i, my`. Corpus unchanged. Now the default in `search()`; baseline: `search(q, k, stopwords=STOPWORDS)`.

| Type | hit@1 | hit@5 | MRR |
|---|---|---|---|
| Act wording (8) | 62% | 100% | 0.76 |
| Everyday (21) | 33% | 71% | 0.47 |
| Definition (2) | 0% | 50% | 0.26 |
| Reference (1) | 0% | 100% | 0.50 |

Findings:
- hit@5 66% → 78% (11 → 7 misses). hit@1 unchanged.
- Fixed near misses #5, #17, #21, #30. #2 (data breach) rank 17 → 9: s88 no longer wins.
- #13 "What is a responsible party?" still rank ~41: the term is in almost every section, and the definition is buried in s1 (largest chunk). → Split s1 per definition.
- #32 rank 40 → never returned: "does" was its only match. Removing words can hurt too.
- Remaining misses are mostly vocabulary mismatch (#2, #20, #25, #32).

## 3. Section 1 split into one chunk per definition (2 Dec 2026)

34 definition chunks replace the single s1 chunk (149 chunks total). Each starts with `Section 1 — Definition: <term>`; largest is now ~1,350 chars (s1 was ~8,800). The intro line "1. In this Act, unless the context indicates otherwise—" is dropped. Query stopwords as in experiment 2.

| Type | hit@1 | hit@5 | MRR |
|---|---|---|---|
| Act wording (8) | 75% | 100% | 0.82 |
| Everyday (21) | 29% | 62% | 0.44 |
| Definition (2) | 50% | 100% | 0.67 |
| Reference (1) | 0% | 100% | 0.50 |

Findings:
- **Mixed.** hit@1 and MRR up, hit@5 down (78% → 75%, 7 → 8 misses).
- Fixed: #13 "What is a responsible party?" (rank ~41 → in top 5). Definition questions 50% → 100% hit@5.
- Broke: #5 (rank 11) and #21 (rank 6). Short definition chunks full of common words ("data", "information", "person") now **crowd the top 5**: #5's top 5 is `[69, 1, 1, 1, 24]`, #32's is `[1, 1, 46, 50, 1]`.
- Several s1 chunks can take several top-5 slots, but they all count as the same section.

## 4. One result per section (2 Dec 2026)

`search(..., one_per_section=True)` (now the default): rank all chunks, keep only the best chunk from each section, then take the top k. Experiment 3: `one_per_section=False`.

Findings:
- **No change in any metric.** Kept anyway: the top 5 no longer repeats section 1, which matters for answers and citations.
- #5 rank 11 → 8 and #20 rank 71 → 66: closer, but still outside the top 5.
- #21 (rank 6) unchanged: its top 5 had no duplicates to remove.
- Lesson: the duplicate s1 chunks weren't what pushed the misses out; other sections outrank them anyway.

## 5. Stemming (2 Dec 2026)

PyStemmer English stemmer on corpus and query (separate stemmed index). `search(..., stem=True)`; experiment 4: `stem=False`.

| Type | hit@1 | hit@5 | MRR |
|---|---|---|---|
| Act wording (8) | 62% | 88% | 0.77 |
| Everyday (21) | 38% | 62% | 0.49 |
| Definition (2) | 50% | 100% | 0.67 |
| Reference (1) | 0% | 100% | 0.50 |

Findings:
- **Mixed.** hit@1 and MRR up, hit@5 down (75% → 72%, 8 → 9 misses).
- Helped: #21 "collected … purpose" rank 6 → 3 (`collected`/`collection` → `collect`); #18, #19, #28 moved up to rank 1–2.
- Hurt: #17 (3 → 6) and #30 (5 → 7) dropped out of the top 5; #22 8 → 15.
- Likely cause: the stemmer merges `personal` → `person` (and `information` → `inform`), making very common words even more common across chunks.
- First attempt had the stemmed query searching the unstemmed index: hit@5 fell to 41% and some questions returned nothing. The eval caught it.

## Where keyword search stands

- Best hit@5: **78%** (experiment 2). Best hit@1 / MRR: **44% / 0.57** (experiment 5).
- Experiments 3–5 each moved hit@5 by about one question either way. With 32 questions, that's within noise.
- For RAG, **hit@5 matters most**: the LLM reads all top 5 chunks, so rank 1 vs rank 3 barely matters.
- Remaining misses are vocabulary mismatch, which keyword tweaks can't fix: "data breach" / "security compromise", "service providers" / "operator", "sue" / "civil remedies", "based outside South Africa" / "not domiciled in the Republic".

## 6. Embeddings (2 Dec 2026)

`fastembed` with `BAAI/bge-small-en-v1.5` (384 dimensions, max 512 tokens), cosine similarity in numpy, one result per section. Same 149 chunks; `ask_popia.embeddings.search`.

| Type | hit@1 | hit@5 | MRR |
|---|---|---|---|
| Act wording (8) | 62% | 100% | 0.78 |
| Everyday (21) | 43% | 81% | 0.60 |
| Definition (2) | 50% | 100% | 0.67 |
| Reference (1) | 0% | 100% | 0.20 |

Findings:
- **Best result so far:** hit@5 88% (4 misses), vs 75% for BM25 (exp. 4). Everyday questions 62% → 81%.
- Fixed vocabulary mismatches BM25 couldn't: #2 data breach (rank 9 → 2, finds s22 "security compromises"), #20 service providers (66 → 1, finds s21 "operator"), #5 overseas server (8 → 1), #15 report a company (22 → 5), #21 (6 → 2).
- Broke one: #9 "find out what information a company holds about me" (rank 1 → 6).
- Still missing: #22 household use (rank 26), #25 sue (rank 26), #32 company outside SA (rank 57).
- Reference question "What does section 72 say?" dropped to rank 5 (MRR 0.20): embeddings are weaker at exact terms like section numbers. → BM25's strength.
- Scores are close together (0.62–0.71), so small wording changes can reorder results.

## 7. Hybrid search, reciprocal rank fusion (2 Dec 2026)

`ask_popia.hybrid.search`: full BM25 ranking (question-word stopwords, no stemming) + full embeddings ranking, fused with RRF (`1/(60 + rank)` summed over both), then one result per section.

| Type | hit@1 | hit@5 | MRR |
|---|---|---|---|
| Act wording (8) | 75% | 100% | 0.88 |
| Everyday (21) | 43% | 76% | 0.60 |
| Definition (2) | 50% | 100% | 0.75 |
| Reference (1) | 100% | 100% | 1.00 |

Findings:
- **Mixed vs embeddings:** best hit@1 (53%) and MRR (0.69) so far, but hit@5 down 88% → 84% (4 → 5 misses).
- Got back BM25's wins: #9 (rank 6 → 2), "section 72" (5 → 1). Many questions moved up to rank 1.
- Broke: #20 service providers (rank 1 → 15) and #15 report a company (5 → 8). In both, BM25 ranked the answer very low (66, 22), and RRF gives both methods equal say, so one bad ranking drags it down.
- Still missing: #22, #25, #32 (both methods rank them low).

## 8. Weighted RRF (2 Dec 2026)

Each ranking contributes `weight / (60 + rank)`. BM25 weight fixed at 1; embedding weight swept. Now the default in `hybrid.search` (3.0).

| Embedding weight | hit@1 | hit@5 | MRR | Misses |
|---|---|---|---|---|
| 1 (= exp. 7) | 53% | 84% | 0.69 | #15, #20, #22, #25, #32 |
| 1.5 | 53% | 84% | 0.69 | same |
| 2 | 59% | 84% | 0.73 | same |
| **3** | **59%** | **91%** | **0.73** | #22, #25, #32 |
| 4 | 59% | 91% | 0.73 | same |
| 100 (≈ embeddings only) | 47% | 88% | 0.64 | #9, #22, #25, #32 |

Findings:
- **Best on every metric so far.** Keeps embeddings' wins (#15, #20 back in top 5) *and* BM25's (#9, "section 72").
- Sanity check: weight 100 reproduces experiment 6 (embeddings only) exactly.
- **Caveat: tuned on the eval set.** The weight was picked using the same 32 questions it's scored on, so 91% is optimistic. Needs fresh questions to confirm.
- Remaining misses (#22 household use, #25 sue, #32 company outside SA) are low in both rankings: fusion can't fix what neither method finds.

## Next

- Write 10–15 new questions (not used for tuning) to check the 91% holds
- Generation: answer from the top 5 chunks with citations
- Embeddings / hybrid search
