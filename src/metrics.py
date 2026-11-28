"""Interval accounting for a fixed review budget."""

import math


def merge(intervals):
    result = []
    for start, end in sorted(intervals):
        if type(start) is not int or type(end) is not int or start < 0 or end <= start:
            raise ValueError("Invalid half-open interval")
        if result and start <= result[-1][1]:
            result[-1][1] = max(end, result[-1][1])
        else:
            result.append([start, end])
    return result


def intersect_length(a, b):
    left, right = merge(a), merge(b)
    i = j = total = 0
    while i < len(left) and j < len(right):
        total += max(0, min(left[i][1], right[j][1]) - max(left[i][0], right[j][0]))
        if left[i][1] < right[j][1]:
            i += 1
        else:
            j += 1
    return total


def gold_intervals(response, labels, remove_implicit=False):
    selected = []
    for label in labels:
        start, end = label["start"], label["end"]
        if (
            type(start) is not int
            or type(end) is not int
            or not 0 <= start < end <= len(response)
        ):
            raise ValueError("Annotation bounds are invalid")
        if response[start:end] != label["text"]:
            raise ValueError("Annotation text differs from its source interval")
        if not remove_implicit or not label.get("implicit_true", False):
            selected.append([start, end])
    return merge(selected)


def budget(count, fraction=0.2):
    if type(count) is not int or count < 0 or not 0 <= fraction <= 1:
        raise ValueError("Invalid review budget")
    return math.ceil(fraction * count)


def rank_key(score):
    return round(float(score), 10)


def rank(rows, scores):
    if len(rows) != len(scores) or not all(math.isfinite(v) for v in scores):
        raise ValueError("Every unit requires a finite score")
    return sorted(
        range(len(rows)),
        key=lambda i: (-rank_key(scores[i]), rows[i]["response_id"], rows[i]["start"]),
    )


def recall(captured, total):
    return captured / total if total else None


def assess(delta, low, high):
    if any(v is None or not math.isfinite(v) for v in (delta, low, high)):
        return "inconclusive"
    return "met" if delta >= 0.05 and low > 0 else "missed"
