"""Prespecified secondary descriptions; none select a primary policy."""

from collections import defaultdict


def auc(labels, scores):
    if len(labels) != len(scores):
        raise ValueError("AUC arrays differ")
    scores = [round(float(value), 10) for value in scores]
    positives = sum(labels)
    negatives = len(labels) - positives
    if positives == 0 or negatives == 0:
        return None
    ordered = sorted(zip(scores, labels))
    rank_sum = 0.0
    i = 0
    while i < len(ordered):
        j = i + 1
        while j < len(ordered) and ordered[j][0] == ordered[i][0]:
            j += 1
        rank_sum += ((i + 1 + j) / 2) * sum(label for _, label in ordered[i:j])
        i = j
    return (rank_sum - positives * (positives + 1) / 2) / (positives * negatives)


def describe(rows, sources, scores, policy_sources):
    by_response = defaultdict(list)
    for i, r in enumerate(rows):
        by_response[(r["source_id"], r["response_id"])].append(i)
    labels, probabilities = [], {key: [] for key in scores}
    for source in sources:
        for a, rid in enumerate(source["response_ids"]):
            indices = by_response[(source["source_id"], rid)]
            positive = source["gold_by_response"][a] > 0
            labels.append(positive)
            for key, values in scores.items():
                # Empty saved answers have risk0 for this secondary description.
                probabilities[key].append(
                    max((values[i] for i in indices), default=0.0)
                )
    source_rows = defaultdict(list)
    for row in rows:
        source_rows[row["source_id"]].append(row)
    policies = {}
    for key, records in policy_sources.items():
        generators = {
            str(a): {
                "gold_captured": 0,
                "gold_total": 0,
                "review_units": 0,
                "positive_review_units": 0,
            }
            for a in range(6)
        }
        types = defaultdict(lambda: {"captured": 0, "unit_covered_total": 0})
        for source in sources:
            for a, value in enumerate(source["gold_by_response"]):
                generators[str(a)]["gold_total"] += value
        for record in records:
            local = source_rows[record["source_id"]]
            chosen = set(record["selected_units"])
            for i, row in enumerate(local):
                for kind, chars in row["gold_type_chars"].items():
                    types[kind]["unit_covered_total"] += chars
                    if i in chosen:
                        types[kind]["captured"] += chars
                if i in chosen:
                    g = generators[str(row["answer_index"])]
                    g["gold_captured"] += row["gold_chars"]
                    g["review_units"] += 1
                    g["positive_review_units"] += row["gold_chars"] > 0
        for result in generators.values():
            result["char_recall"] = (
                result["gold_captured"] / result["gold_total"]
                if result["gold_total"]
                else None
            )
        for result in types.values():
            result["unit_covered_recall"] = (
                result["captured"] / result["unit_covered_total"]
                if result["unit_covered_total"]
                else None
            )
        policies[key] = {
            "response_auroc": auc(labels, probabilities[key]),
            "per_generator": generators,
            "annotation_types": dict(types),
        }
    return {
        "scope": "Descriptive only; no secondary success claim or human-usability measurement.",
        "type_denominator": "Gold characters covered by a trimmed review unit; report outside-unit gold separately.",
        "empty_answer_secondary_risk": 0,
        "policies": policies,
    }
