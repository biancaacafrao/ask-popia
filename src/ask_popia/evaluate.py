"""Measure how well retrieval finds the right sections for the questions in data/eval/questions.jsonl.

Run from the project root: uv run python -m ask_popia.evaluate

Metrics (a question counts as a hit if ANY of its expected sections is found):
- hit@1: the top result is an expected section
- hit@5: an expected section is somewhere in the top 5
- MRR (mean reciprocal rank): average of 1/rank of the first expected section
  (rank 1 -> 1.0, rank 2 -> 0.5, rank 5 -> 0.2, not found -> 0). Rewards ranking it higher.
"""
from collections import defaultdict

from ask_popia.jsonl import read_jsonl
from ask_popia.retriever import chunks, search

QUESTIONS_PATH = "data/eval/questions.jsonl"
K = 5


def first_expected_rank(question, search_fn):
    """Rank (1 = best) of the first expected section in the full ranking, or None if never returned."""
    # Ask for every chunk, so for misses we can still see how far down the answer was.
    results = search_fn(question["question"], k=len(chunks))
    for rank, (_score, chunk) in enumerate(results, start=1):
        if chunk["section"] in question["expected_sections"]:
            return rank, results
    return None, results


def summarise(ranks):
    """hit@1, hit@K and MRR for a list of ranks (None = not found)."""
    n = len(ranks)
    return {
        "n": n,
        "hit@1": sum(r == 1 for r in ranks if r) / n,
        f"hit@{K}": sum(r <= K for r in ranks if r) / n,
        "mrr": sum(1 / r for r in ranks if r) / n,
    }


def evaluate(search_fn=search):
    """Run every question through search_fn. Pass a different search function to compare retrievers."""
    questions = list(read_jsonl(QUESTIONS_PATH))
    rows = []
    for question in questions:
        rank, results = first_expected_rank(question, search_fn)
        top = [chunk["section"] for _score, chunk in results[:K]]
        rows.append({**question, "rank": rank, "top": top})
    return rows


def print_report(rows):
    def line(label, stats):
        return (f"{label:<14} n={stats['n']:>2}   hit@1 {stats['hit@1']:>4.0%}   "
                f"hit@{K} {stats[f'hit@{K}']:>4.0%}   MRR {stats['mrr']:.2f}")

    print(line("ALL", summarise([row["rank"] for row in rows])))
    by_type = defaultdict(list)
    for row in rows:
        by_type[row["type"]].append(row["rank"])
    for question_type, ranks in sorted(by_type.items()):
        print(line(f"  {question_type}", summarise(ranks)))

    misses = [row for row in rows if row["rank"] is None or row["rank"] > K]
    print(f"\nMisses (expected section not in top {K}): {len(misses)}")
    for row in misses:
        rank = "never returned" if row["rank"] is None else f"rank {row['rank']}"
        print(f"  #{row['id']:<3} {row['question']}")
        print(f"       expected {row['expected_sections']} ({rank}); top {K} were {row['top']}")


def main():
    print_report(evaluate())


if __name__ == "__main__":
    main()
