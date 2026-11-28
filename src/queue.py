"""Policy ordering and counts; every policy receives the same unit budget."""

from collections import defaultdict
import hashlib
import math

from .metrics import budget, rank, rank_key

CONTROL_KEYS = (
    "answer",
    "char_distance",
    "context_novelty",
    "evidence",
    "hash",
    "late",
    "long",
)


def heuristic_scores(rows, policy):
    if policy == "hash":
        return [
            int(
                hashlib.sha256(
                    (
                        "review-v1|"
                        + r["source_id"]
                        + "|"
                        + r["response_id"]
                        + "|"
                        + str(r["start"])
                    ).encode()
                ).hexdigest(),
                16,
            )
            / (2**256)
            for r in rows
        ]
    if policy == "late":
        return [r["evidence"][4] for r in rows]
    if policy == "long":
        return [float(r["end"] - r["start"]) for r in rows]
    if policy == "context_novelty":
        return [r["evidence"][0] for r in rows]
    if policy == "char_distance":
        return [r["evidence"][2] for r in rows]
    raise ValueError("Unknown heuristic policy: " + policy)


def order(rows, policy, scores):
    if policy != "answer":
        return rank(rows, scores)
    if len(rows) != len(scores) or not all(math.isfinite(v) for v in scores):
        raise ValueError("Invalid answer-level scores")
    grouped = defaultdict(list)
    for i, row in enumerate(rows):
        grouped[row["response_id"]].append(i)
    answers = sorted(
        grouped, key=lambda rid: (-rank_key(max(scores[i] for i in grouped[rid])), rid)
    )
    return [
        i
        for rid in answers
        for i in sorted(grouped[rid], key=lambda i: rows[i]["start"])
    ]


def counts(rows, ordering, source, fraction=0.2):
    if sorted(ordering) != list(range(len(rows))):
        raise ValueError("Ordering is not a full unit permutation")
    selected = ordering[: budget(len(rows), fraction)]
    return {
        "review_units": len(selected),
        "all_units": len(rows),
        "positive_review_units": sum(rows[i]["gold_chars"] > 0 for i in selected),
        "all_positive_units": sum(r["gold_chars"] > 0 for r in rows),
        "gold_captured": sum(rows[i]["gold_chars"] for i in selected),
        "gold_total": source["gold_total"],
        "without_implicit_captured": sum(
            rows[i]["gold_without_implicit_chars"] for i in selected
        ),
        "without_implicit_total": source["without_implicit_total"],
        "review_chars": sum(rows[i]["end"] - rows[i]["start"] for i in selected),
        "all_chars": source["all_chars"],
        "selected_units": selected,
    }


def aggregate(records):
    keys = (
        "review_units",
        "all_units",
        "positive_review_units",
        "all_positive_units",
        "gold_captured",
        "gold_total",
        "without_implicit_captured",
        "without_implicit_total",
        "review_chars",
        "all_chars",
    )
    totals = {key: sum(r[key] for r in records) for key in keys}

    def ratio(a, b):
        return totals[a] / totals[b] if totals[b] else None

    return {
        **totals,
        "char_recall": ratio("gold_captured", "gold_total"),
        "unit_precision": ratio("positive_review_units", "review_units"),
        "unit_recall": ratio("positive_review_units", "all_positive_units"),
        "without_implicit_recall": ratio(
            "without_implicit_captured", "without_implicit_total"
        ),
        "review_char_fraction": ratio("review_chars", "all_chars"),
        "clean_review_units": totals["review_units"] - totals["positive_review_units"],
    }
