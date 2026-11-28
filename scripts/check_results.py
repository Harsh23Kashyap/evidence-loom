"""Independent scalar recount. This module imports no producer implementation."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ATOL = RTOL = 1e-10
STATIONARITY_LIMIT = 1e-8 + 1e-12
MODELS = (
    "gpt-3.5-turbo-0613",
    "gpt-4-0613",
    "llama-2-13b-chat",
    "llama-2-70b-chat",
    "llama-2-7b-chat",
    "mistral-7B-instruct",
)
KINDS = ("evidence", "extension", "variation")
LAMBDA_KEYS = ("0.001", "0.01", "0.1", "1.0")
CONTROLS = (
    "answer",
    "char_distance",
    "context_novelty",
    "evidence",
    "hash",
    "late",
    "long",
)
POLICIES = (
    "char_distance",
    "context_novelty",
    "hash",
    "late",
    "long",
    "evidence",
    "extension",
    "variation",
    "answer",
)
COUNT_KEYS = (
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
ROW_KEYS = {
    "answer_index",
    "unit_index",
    "start",
    "end",
    "evidence",
    "variation",
    "model",
    "source_id",
    "response_id",
    "gold_chars",
    "gold_without_implicit_chars",
    "gold_type_chars",
}
SOURCE_KEYS = {
    "source_id",
    "response_ids",
    "gold_total",
    "without_implicit_total",
    "all_chars",
    "response_chars",
    "gold_by_response",
    "gold_outside_units",
}
RAW_HASHES = {
    "source_info.jsonl": "0dffc26ea9f3c1c3d7c7e8336b56ef1646e3cec876edffcca3c9c624d12d578b",
    "response.jsonl": "e4c2e4ac24fff676d8984cc61c35d791612fadc58015335d97dd632375e18073",
}
STOPWORDS = frozenset(
    "a about above after again against all am an and any are as at be because been before being below between both but by can could did do does doing down during each few for from further had has have having he her here hers herself him himself his how i if in into is it its itself just me more most my myself no nor not of off on once only or other our ours ourselves out over own same she should so some such than that the their theirs them themselves then there these they this those through to too under until up very was we were what when where which while who whom why will with would you your yours yourself yourselves".split()
)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def loads(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            assert key not in result, "Duplicate JSON key"
            result[key] = value
        return result

    def constant(value):
        raise AssertionError("Nonfinite JSON literal: " + value)

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def read(path):
    return loads(Path(path).read_text())


def read_rows(path):
    with gzip.open(path, "rt") as stream:
        return [loads(line) for line in stream]


def number(value):
    assert type(value) in (int, float) and math.isfinite(value), (
        "Expected a finite number"
    )
    return float(value)


def integer(value, minimum=0):
    assert type(value) is int and value >= minimum, "Expected a nonnegative integer"
    return value


def same(actual, expected, at="value"):
    if type(expected) is dict:
        assert type(actual) is dict and set(actual) == set(expected), (
            at + ": object keys"
        )
        for key in expected:
            same(actual[key], expected[key], at + "." + str(key))
    elif type(expected) is list:
        assert type(actual) is list and len(actual) == len(expected), (
            at + ": list length"
        )
        for index, (left, right) in enumerate(zip(actual, expected, strict=True)):
            same(left, right, at + "[" + str(index) + "]")
    elif type(expected) is float:
        assert math.isclose(number(actual), expected, rel_tol=RTOL, abs_tol=ATOL), (
            at + ": numeric mismatch"
        )
    else:
        assert type(actual) is type(expected) and actual == expected, (
            at + ": exact mismatch"
        )


def cohort_sort(ids):
    return sorted(
        ids,
        key=lambda value: (
            hashlib.sha256(("evidence-loom-v1|" + value).encode()).hexdigest(),
            value,
        ),
    )


def check_cohorts(cohorts):
    assert set(cohorts) == {"schema", "revision", "order", "fit", "development", "test"}
    assert cohorts["schema"] == "evidence-loom/cohorts-v1"
    assert cohorts["revision"] == "c103204b9ce28d6bbad859304bf30de72b8ed8fe"
    assert (
        cohorts["order"] == "sha256(evidence-loom-v1|source_id), then source_id string"
    )
    for split, count in [("fit", 587), ("development", 252), ("test", 150)]:
        values = cohorts[split]
        assert len(values) == count and all(type(value) is str for value in values)
        assert len(set(values)) == count
    train = cohorts["fit"] + cohorts["development"]
    assert (
        cohort_sort(train) == train and cohort_sort(cohorts["test"]) == cohorts["test"]
    )
    assert not set(train) & set(cohorts["test"])


def check_plan(plan, test_ids):
    from numpy.random import Generator, PCG64

    assert set(plan) == {"schema", "seed", "generator", "test_source_ids", "indices"}
    assert plan["schema"] == "evidence-loom/bootstrap-v1"
    assert type(plan["seed"]) is int and plan["seed"] == 20261128
    assert plan["generator"] == "numpy.PCG64" and plan["test_source_ids"] == test_ids
    assert len(test_ids) == 150
    indices = plan["indices"]
    assert type(indices) is list and len(indices) == 6000
    assert all(
        type(row) is list
        and len(row) == 150
        and all(type(i) is int and 0 <= i < 150 for i in row)
        for row in indices
    )
    assert (
        indices
        == Generator(PCG64(20261128)).integers(0, 150, size=(6000, 150)).tolist()
    )
    return indices


def freeze_check(root):
    path = root / "results/scientific-freeze.json"
    frozen = read(path)
    names = []
    for item in frozen["files"]:
        name = item["path"]
        current = root / name
        assert not Path(name).is_absolute() and current.resolve().is_relative_to(
            root.resolve()
        )
        assert not current.is_symlink() and sha(current) == item["sha256"], (
            "Frozen scientific bytes changed: " + name
        )
        names.append(name)
    assert len(names) == len(set(names))
    required = {
        "PROTOCOL.md",
        "scripts/check_results.py",
        "tests/test_validation.py",
        "results/cohorts.json",
        "results/bootstrap-plan.json",
    }
    assert required <= set(names), (
        "Independent checker and prospective plans must be frozen"
    )
    private = []
    for item in frozen.get("private_inputs", []):
        current = root / item["path"]
        assert not Path(
            item["path"]
        ).is_absolute() and current.resolve().is_relative_to(root.resolve())
        if current.exists():
            assert not current.is_symlink() and sha(current) == item["sha256"]
        else:
            private.append(item["path"])
    return sha(path), private


def sentence_spans(text):
    assert type(text) is str
    ends = [match.end() for match in re.finditer(r"[\r\n]|[.!?](?=\s)", text)]
    if not ends or ends[-1] != len(text):
        ends.append(len(text))
    spans, begin = [], 0
    for end in ends:
        part = text[begin:end]
        left = begin + len(part) - len(part.lstrip())
        right = end - len(part) + len(part.rstrip())
        if left < right:
            spans.append((left, right))
        begin = end
    return spans


def content(text):
    return set(re.findall(r"\w+", text.casefold(), flags=re.UNICODE)) - STOPWORDS


def grams(text):
    value = " " + " ".join(text.casefold().split()) + " "
    return {value[i : i + 3] for i in range(len(value) - 2)}


def numerals(text):
    return {match.replace(",", "") for match in re.findall(r"\d+(?:[.,]\d+)*%?", text)}


def overlap_count(a, b):
    return sum(value in b for value in a)


def similarity(a, b):
    size = len(a) + len(b) - overlap_count(a, b)
    return overlap_count(a, b) / size if size else 0.0


def gram_cosine(a, b):
    return overlap_count(a, b) / math.sqrt(len(a) * len(b)) if a and b else 0.0


def passage_parts(raw):
    assert type(raw) is str
    markers = list(re.finditer(r"(?im)^\s*passage\s+([0-9]+)\s*:", raw))
    assert [int(marker[1]) for marker in markers] == [1, 2, 3], "Passage parse failure"
    assert not raw[: markers[0].start()].strip()
    parts = [
        raw[marker.end() : markers[i + 1].start() if i < 2 else len(raw)].strip()
        for i, marker in enumerate(markers)
    ]
    assert all(parts)
    return parts


def annotation_masks(text, labels):
    assert type(labels) is list
    primary, strict = bytearray(len(text)), bytearray(len(text))
    kinds = {}
    for label in labels:
        start, end = integer(label["start"]), integer(label["end"])
        assert start < end <= len(text) and text[start:end] == label["text"], (
            "Annotation interval/text mismatch"
        )
        kind = label["label_type"]
        assert type(kind) is str and kind
        implicit = label.get("implicit_true", False)
        assert implicit is None or type(implicit) is bool
        kinds.setdefault(kind, bytearray(len(text)))
        primary[start:end] = b"\x01" * (end - start)
        kinds[kind][start:end] = b"\x01" * (end - start)
        if implicit is not True:
            strict[start:end] = b"\x01" * (end - start)
    return primary, strict, kinds


def raw_group(source_id, source, records):
    """An independent character-mask/feature reconstruction of one source."""
    records = sorted(records, key=lambda row: MODELS.index(row["model"]))
    assert tuple(row["model"] for row in records) == MODELS
    passages = passage_parts(source["source_info"]["passages"])
    texts = [row["response"] for row in records]
    parsed = [sentence_spans(text) for text in texts]
    word_sets = [
        [content(text[left:right]) for left, right in spans]
        for text, spans in zip(texts, parsed)
    ]
    evidence_words = [content(text) for text in passages]
    evidence_grams = [grams(text) for text in passages]
    all_words = set().union(*evidence_words)
    all_numbers = set().union(*(numerals(text) for text in passages))
    annotations = [
        annotation_masks(text, row["labels"]) for text, row in zip(texts, records)
    ]
    rows = []
    for answer, spans in enumerate(parsed):
        for unit, (left, right) in enumerate(spans):
            text = texts[answer][left:right]
            words = word_sets[answer][unit]
            novelty = 1 - overlap_count(words, all_words) / len(words) if words else 0.0
            best = (
                max(
                    (
                        overlap_count(words, group) / len(words)
                        for group in evidence_words
                    ),
                    default=0,
                )
                if words
                else 1.0
            )
            char_set = grams(text)
            distance = (
                1 - max(gram_cosine(char_set, group) for group in evidence_grams)
                if char_set
                else 0.0
            )
            nums = numerals(text)
            number_novelty = (
                1 - overlap_count(nums, all_numbers) / len(nums) if nums else 0.0
            )
            agreement = [
                max(
                    (similarity(words, other) for other in word_sets[index]),
                    default=0.0,
                )
                for index in range(6)
                if index != answer
            ]
            maximum = max(agreement)
            primary, strict, types = annotations[answer]
            rows.append(
                {
                    "answer_index": answer,
                    "unit_index": unit,
                    "start": left,
                    "end": right,
                    "evidence": [
                        novelty,
                        1 - best,
                        distance,
                        number_novelty,
                        (unit + 0.5) / len(spans),
                        math.log1p(len(words)),
                    ],
                    "variation": [
                        1 - maximum,
                        1 - math.fsum(agreement) / 5,
                        novelty * maximum,
                    ],
                    "model": [float(index == answer) for index in range(6)],
                    "source_id": source_id,
                    "response_id": records[answer]["id"],
                    "gold_chars": sum(primary[left:right]),
                    "gold_without_implicit_chars": sum(strict[left:right]),
                    "gold_type_chars": {
                        key: sum(mask[left:right])
                        for key, mask in sorted(types.items())
                    },
                }
            )
    source_row = {
        "source_id": source_id,
        "response_ids": [row["id"] for row in records],
        "gold_total": sum(sum(masks[0]) for masks in annotations),
        "without_implicit_total": sum(sum(masks[1]) for masks in annotations),
        "all_chars": sum(map(len, texts)),
        "response_chars": list(map(len, texts)),
        "gold_by_response": [sum(masks[0]) for masks in annotations],
    }
    source_row["gold_outside_units"] = source_row["gold_total"] - sum(
        row["gold_chars"] for row in rows
    )
    return rows, source_row


def load_raw(directory):
    present = [(directory / name).exists() for name in RAW_HASHES]
    assert all(present) or not any(present), (
        "Only part of the pinned raw source is present"
    )
    if not any(present):
        return None
    for name, expected in RAW_HASHES.items():
        assert sha(directory / name) == expected, "Raw source identity differs"
    source_rows = [
        loads(line)
        for line in (directory / "source_info.jsonl").read_text().splitlines()
    ]
    response_rows = [
        loads(line) for line in (directory / "response.jsonl").read_text().splitlines()
    ]
    assert len({row["source_id"] for row in source_rows}) == len(source_rows)
    assert len({row["id"] for row in response_rows}) == len(response_rows)
    sources = {row["source_id"]: row for row in source_rows if row["task_type"] == "QA"}
    grouped = defaultdict(list)
    for row in response_rows:
        if row["source_id"] in sources:
            grouped[row["source_id"]].append(row)
    assert len(sources) == 989
    official, qualities = {}, {}
    for key in sources:
        records = sorted(grouped[key], key=lambda row: MODELS.index(row["model"]))
        assert tuple(row["model"] for row in records) == MODELS
        splits = {row["split"] for row in records}
        assert len(splits) == 1 and splits <= {"train", "test"}
        official[key] = splits.pop()
        qualities[key] = [row["quality"] for row in records]
    return sources, grouped, official, qualities


def validate_units(rows, sources, source_ids):
    assert [source["source_id"] for source in sources] == source_ids
    assert len(source_ids) == len(set(source_ids))
    grouped = {key: [] for key in source_ids}
    identities, seen_source_order = set(), []
    current = None
    by_source = {source["source_id"]: source for source in sources}
    all_response_ids = [rid for source in sources for rid in source["response_ids"]]
    assert len(all_response_ids) == len(set(all_response_ids)), (
        "Response IDs repeat across sources"
    )
    for source in sources:
        assert set(source) == SOURCE_KEYS
        assert len(source["response_ids"]) == len(set(source["response_ids"])) == 6
        assert all(type(value) is str for value in source["response_ids"])
        assert len(source["response_chars"]) == len(source["gold_by_response"]) == 6
        for length, gold in zip(
            source["response_chars"], source["gold_by_response"], strict=True
        ):
            assert integer(gold) <= integer(length)
        assert integer(source["all_chars"]) == sum(source["response_chars"])
        assert integer(source["gold_total"]) == sum(source["gold_by_response"])
        assert integer(source["without_implicit_total"]) <= source["gold_total"]
        integer(source["gold_outside_units"])
    for row in rows:
        assert set(row) == ROW_KEYS
        key = row["source_id"]
        assert key in grouped and type(row["response_id"]) is str
        if key != current:
            seen_source_order.append(key)
            current = key
        source = by_source[key]
        answer = integer(row["answer_index"])
        integer(row["unit_index"])
        assert answer < 6 and row["response_id"] == source["response_ids"][answer]
        start, end = integer(row["start"]), integer(row["end"])
        assert start < end <= source["response_chars"][answer]
        assert (
            integer(row["gold_without_implicit_chars"])
            <= integer(row["gold_chars"])
            <= end - start
        )
        assert type(row["gold_type_chars"]) is dict and all(
            type(k) is str and integer(v) <= row["gold_chars"]
            for k, v in row["gold_type_chars"].items()
        )
        assert (
            len(row["evidence"]) == 6
            and len(row["variation"]) == 3
            and len(row["model"]) == 6
        )
        for value in row["evidence"] + row["variation"] + row["model"]:
            number(value)
        assert all(
            -ATOL <= v <= 1 + ATOL for v in row["evidence"][:4] + row["variation"]
        )
        assert 0 < row["evidence"][4] < 1 and row["evidence"][5] >= 0
        same(row["model"], [float(index == answer) for index in range(6)])
        identity = (key, row["response_id"], start)
        assert identity not in identities
        identities.add(identity)
        grouped[key].append(row)
    assert seen_source_order == [key for key in source_ids if grouped[key]], (
        "Source block order changed"
    )
    for key in source_ids:
        local = grouped[key]
        assert [(row["answer_index"], row["unit_index"]) for row in local] == sorted(
            (row["answer_index"], row["unit_index"]) for row in local
        )
        for answer in range(6):
            units = [row for row in local if row["answer_index"] == answer]
            assert [row["unit_index"] for row in units] == list(range(len(units)))
            assert all(a["end"] <= b["start"] for a, b in zip(units, units[1:]))
            assert (
                sum(row["gold_chars"] for row in units)
                <= by_source[key]["gold_by_response"][answer]
            )
            for index, row in enumerate(units):
                same(row["evidence"][4], (index + 0.5) / len(units))
        assert (
            by_source[key]["gold_total"] - sum(row["gold_chars"] for row in local)
            == by_source[key]["gold_outside_units"]
        )
        assert (
            sum(row["gold_without_implicit_chars"] for row in local)
            <= by_source[key]["without_implicit_total"]
        )
    return grouped


def vector(row, kind):
    return (
        row["evidence"]
        if kind == "evidence"
        else row["evidence"] + row["variation"]
        if kind == "extension"
        else row["variation"]
    ) + row["model"]


def probability(weights, values):
    z = weights[0] + math.fsum(a * b for a, b in zip(weights[1:], values, strict=True))
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    value = math.exp(z)
    return value / (1 + value)


def validate_model(model, fit_rows, kind, key):
    expected = {
        "lambda",
        "mean",
        "scale",
        "weights",
        "objective",
        "gradient_inf",
        "iterations",
        "n_fit_units",
    }
    assert set(model) == expected and number(model["lambda"]) == float(key)
    assert integer(model["iterations"]) <= 100 and integer(model["n_fit_units"]) == len(
        fit_rows
    )
    x = [vector(row, kind) for row in fit_rows]
    y = [int(row["gold_chars"] > 0) for row in fit_rows]
    assert set(y) == {0, 1} and x, "A mixed-class fit set is required"
    width, size = len(x[0]), len(x)
    constants = [all(row[j] == x[0][j] for row in x) for j in range(width)]
    mean = [
        x[0][j] if constants[j] else math.fsum(row[j] for row in x) / size
        for j in range(width)
    ]
    variance = [
        math.fsum((row[j] - mean[j]) ** 2 for row in x) / size for j in range(width)
    ]
    scale = [
        1.0 if constants[j] else math.sqrt(value) for j, value in enumerate(variance)
    ]
    same(model["mean"], mean)
    same(model["scale"], scale)
    weights = model["weights"]
    assert len(weights) == width + 1 and all(
        math.isfinite(number(value)) for value in weights
    )
    design = [
        [(value - mean[j]) / scale[j] for j, value in enumerate(row)] for row in x
    ]
    errors, losses = [], []
    for values, target in zip(design, y, strict=True):
        z = weights[0] + math.fsum(
            a * b for a, b in zip(weights[1:], values, strict=True)
        )
        errors.append(probability(weights, values) - target)
        losses.append(max(z, 0) + math.log1p(math.exp(-abs(z))) - target * z)
    regularizer = float(key)
    objective = (
        math.fsum(losses) / size
        + regularizer * math.fsum(value * value for value in weights[1:]) / 2
    )
    gradient = [math.fsum(errors) / size] + [
        math.fsum(error * row[j] for error, row in zip(errors, design, strict=True))
        / size
        + regularizer * weights[j + 1]
        for j in range(width)
    ]
    residual = max(map(abs, gradient))
    same(model["objective"], objective)
    same(model["gradient_inf"], residual)
    assert residual <= STATIONARITY_LIMIT, "Independent fit stationarity gate failed"
    return residual


def model_scores(model, rows, kind):
    mean, scale, weights = model["mean"], model["scale"], model["weights"]
    return [
        probability(
            weights,
            [(value - mean[j]) / scale[j] for j, value in enumerate(vector(row, kind))],
        )
        for row in rows
    ]


def scores_for(rows, models, chosen):
    result = {}
    for policy in POLICIES:
        if policy == "hash":
            result[policy] = [
                int(
                    hashlib.sha256(
                        (
                            "review-v1|"
                            + row["source_id"]
                            + "|"
                            + row["response_id"]
                            + "|"
                            + str(row["start"])
                        ).encode()
                    ).hexdigest(),
                    16,
                )
                / (2**256)
                for row in rows
            ]
        elif policy == "late":
            result[policy] = [row["evidence"][4] for row in rows]
        elif policy == "long":
            result[policy] = [float(row["end"] - row["start"]) for row in rows]
        elif policy in ("context_novelty", "char_distance"):
            result[policy] = [
                row["evidence"][0 if policy == "context_novelty" else 2] for row in rows
            ]
        elif policy != "answer":
            result[policy] = model_scores(models[policy][chosen[policy]], rows, policy)
        else:
            result[policy] = result["evidence"]
    return result


def ranking_risk(value):
    return round(number(value), 10)


def queue_order(rows, scores, policy):
    assert len(rows) == len(scores) and all(
        math.isfinite(number(value)) for value in scores
    )
    if policy == "answer":
        by_answer = defaultdict(list)
        for index, row in enumerate(rows):
            by_answer[row["response_id"]].append(index)
        response_ids = sorted(
            by_answer,
            key=lambda rid: (
                -ranking_risk(max(scores[i] for i in by_answer[rid])),
                rid,
            ),
        )
        return [
            index
            for rid in response_ids
            for index in sorted(by_answer[rid], key=lambda i: rows[i]["start"])
        ]
    return sorted(
        range(len(rows)),
        key=lambda index: (
            -ranking_risk(scores[index]),
            rows[index]["response_id"],
            rows[index]["start"],
        ),
    )


def counts_for(rows, source, selected):
    assert len(selected) == len(set(selected)) and all(
        type(i) is int and 0 <= i < len(rows) for i in selected
    )
    return {
        "review_units": len(selected),
        "all_units": len(rows),
        "positive_review_units": sum(rows[i]["gold_chars"] > 0 for i in selected),
        "all_positive_units": sum(row["gold_chars"] > 0 for row in rows),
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
    totals = {key: sum(record[key] for record in records) for key in COUNT_KEYS}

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


def policies(rows, sources, scores, fraction=0.2):
    assert list(scores) == list(POLICIES)
    grouped = {source["source_id"]: [] for source in sources}
    for index, row in enumerate(rows):
        grouped[row["source_id"]].append(index)
    result = {}
    for policy in POLICIES:
        records = []
        for source in sources:
            indices = grouped[source["source_id"]]
            local = [rows[index] for index in indices]
            values = [scores[policy][index] for index in indices]
            ordering = queue_order(local, values, policy)
            limit = math.ceil(fraction * len(local))
            records.append(
                {
                    "source_id": source["source_id"],
                    **counts_for(local, source, ordering[:limit]),
                }
            )
        result[policy] = {"sources": records, "aggregate": aggregate(records)}
    return result


def predictions_check(path, rows, scores):
    values = read_rows(path)
    expected = [
        {
            "source_id": row["source_id"],
            "response_id": row["response_id"],
            "start": row["start"],
            "scores": {policy: scores[policy][index] for policy in POLICIES},
        }
        for index, row in enumerate(rows)
    ]
    assert all(list(value["scores"]) == list(POLICIES) for value in values)
    same(values, expected, path.name)


def quantile(values, q):
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low, high = math.floor(position), math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def bootstrap(primary, baseline, indices):
    assert [row["source_id"] for row in primary] == [
        row["source_id"] for row in baseline
    ]
    assert all(
        a["gold_total"] == b["gold_total"]
        for a, b in zip(primary, baseline, strict=True)
    )
    draws, undefined = [], []
    for index, selected in enumerate(indices):
        denominator = sum(primary[i]["gold_total"] for i in selected)
        numerator = sum(
            primary[i]["gold_captured"] - baseline[i]["gold_captured"] for i in selected
        )
        draws.append(numerator / denominator if denominator else None)
        if not denominator:
            undefined.append(index)
    denominator = sum(row["gold_total"] for row in primary)
    point = (
        sum(
            a["gold_captured"] - b["gold_captured"]
            for a, b in zip(primary, baseline, strict=True)
        )
        / denominator
        if denominator
        else None
    )
    interval = None if undefined else [quantile(draws, 0.025), quantile(draws, 0.975)]
    status = (
        "inconclusive"
        if point is None or interval is None
        else "met"
        if point >= 0.05 and interval[0] > 0
        else "missed"
    )
    return {
        "status": status,
        "delta": point,
        "ci95": interval,
        "undefined_draws": len(undefined),
        "undefined_indices": undefined,
        "draws": draws,
    }


def auc(labels, scores):
    ranked = [ranking_risk(score) for score in scores]
    positive = [score for label, score in zip(labels, ranked, strict=True) if label]
    negative = [score for label, score in zip(labels, ranked, strict=True) if not label]
    if not positive or not negative:
        return None
    wins = math.fsum(
        float(a > b) + 0.5 * float(a == b) for a in positive for b in negative
    )
    return wins / (len(positive) * len(negative))


def secondary(rows, sources, scores, reports):
    positions = defaultdict(list)
    source_rows = {source["source_id"]: [] for source in sources}
    for index, row in enumerate(rows):
        positions[(row["source_id"], row["response_id"])].append(index)
        source_rows[row["source_id"]].append(row)
    truth, by_policy = [], {policy: [] for policy in POLICIES}
    for source in sources:
        for answer, rid in enumerate(source["response_ids"]):
            truth.append(source["gold_by_response"][answer] > 0)
            selected = positions[(source["source_id"], rid)]
            for policy in POLICIES:
                by_policy[policy].append(
                    max((scores[policy][index] for index in selected), default=0.0)
                )
    descriptions = {}
    for policy in POLICIES:
        generators = {
            str(answer): {
                "gold_captured": 0,
                "gold_total": sum(
                    source["gold_by_response"][answer] for source in sources
                ),
                "review_units": 0,
                "positive_review_units": 0,
            }
            for answer in range(6)
        }
        types = {}
        for record in reports[policy]["sources"]:
            selected = set(record["selected_units"])
            for index, row in enumerate(source_rows[record["source_id"]]):
                for kind, chars in row["gold_type_chars"].items():
                    types.setdefault(kind, {"captured": 0, "unit_covered_total": 0})
                    types[kind]["unit_covered_total"] += chars
                    if index in selected:
                        types[kind]["captured"] += chars
                if index in selected:
                    generator = generators[str(row["answer_index"])]
                    generator["gold_captured"] += row["gold_chars"]
                    generator["review_units"] += 1
                    generator["positive_review_units"] += int(row["gold_chars"] > 0)
        for value in generators.values():
            value["char_recall"] = (
                value["gold_captured"] / value["gold_total"]
                if value["gold_total"]
                else None
            )
        for value in types.values():
            value["unit_covered_recall"] = (
                value["captured"] / value["unit_covered_total"]
                if value["unit_covered_total"]
                else None
            )
        descriptions[policy] = {
            "response_auroc": auc(truth, by_policy[policy]),
            "per_generator": generators,
            "annotation_types": types,
        }
    return {
        "scope": "Descriptive only; no secondary success claim or human-usability measurement.",
        "type_denominator": "Gold characters covered by a trimmed review unit; report outside-unit gold separately.",
        "empty_answer_secondary_risk": 0,
        "policies": descriptions,
    }


def raw_parity(raw, cohorts, splits, actual):
    if raw is None:
        return {
            "status": "skipped",
            "reason": "Pinned raw RAGTruth files are absent; no source text or labels were independently reconstructed.",
            "scope": "Numerical artifact/fit/queue checks remain separate from raw source parity.",
        }
    source_rows, responses, official, _ = raw
    train = cohort_sort([key for key, split in official.items() if split == "train"])
    test = cohort_sort([key for key, split in official.items() if split == "test"])
    assert len(train) == 839 and len(test) == 150
    same(cohorts["fit"], train[:587])
    same(cohorts["development"], train[587:])
    same(cohorts["test"], test)
    count = 0
    for split in splits:
        expected_rows, expected_sources = [], []
        for source_id in cohorts[split]:
            rows, source = raw_group(
                source_id, source_rows[source_id], responses[source_id]
            )
            expected_rows.extend(rows)
            expected_sources.append(source)
        same(actual[split][0], expected_rows, split + ".raw_units")
        same(actual[split][1], expected_sources, split + ".raw_sources")
        count += len(expected_rows)
    return {
        "status": "passed",
        "source_groups_checked": sum(len(cohorts[split]) for split in splits),
        "units_and_all_features_checked": count,
        "raw_sha256": RAW_HASHES,
        "method": "Independent Unicode boundaries, character-union masks and scalar set/gram features; no producer imports.",
    }


def check_development(root, cohorts, actual):
    fit_rows = actual["fit"][0]
    dev_rows, dev_sources = actual["development"]
    models = read(root / "results/models.json")
    assert list(models) == list(KINDS)
    residuals, candidates, chosen = {}, {}, {}
    for kind in KINDS:
        assert list(models[kind]) == list(LAMBDA_KEYS)
        candidates[kind], residuals[kind] = [], {}
        for key in LAMBDA_KEYS:
            residuals[kind][key] = validate_model(
                models[kind][key], fit_rows, kind, key
            )
            values = model_scores(models[kind][key], dev_rows, kind)
            local_records = []
            for source in dev_sources:
                indices = [
                    index
                    for index, row in enumerate(dev_rows)
                    if row["source_id"] == source["source_id"]
                ]
                local = [dev_rows[index] for index in indices]
                ordering = queue_order(
                    local, [values[index] for index in indices], kind
                )
                local_records.append(
                    counts_for(local, source, ordering[: math.ceil(0.2 * len(local))])
                )
            candidates[kind].append(
                {"lambda": float(key), "key": key, **aggregate(local_records)}
            )
        chosen[kind] = sorted(
            candidates[kind], key=lambda row: (-row["gold_captured"], row["lambda"])
        )[0]["key"]
    selection = read(root / "results/selection.json")
    scores = scores_for(dev_rows, models, chosen)
    expected = policies(dev_rows, dev_sources, scores)
    predictions_check(
        root / "results/development-predictions.jsonl.gz", dev_rows, scores
    )
    recorded = read(root / "results/development-policy-sources.json")
    assert list(recorded) == list(POLICIES)
    same(recorded, {key: expected[key]["sources"] for key in POLICIES})
    control = sorted(
        CONTROLS, key=lambda key: (-expected[key]["aggregate"]["gold_captured"], key)
    )[0]
    expected_selection = {
        "schema": "evidence-loom/selection-v1",
        "freeze_sha256": sha(root / "results/scientific-freeze.json"),
        "chosen_lambda": chosen,
        "strongest_control": control,
        "selection_order": ["evidence lambda", "answer schedule", "strongest control"],
        "candidates": candidates,
        "development": {key: expected[key]["aggregate"] for key in POLICIES},
        "test_outcomes_observed": False,
    }
    same(selection, expected_selection, "development.selection")
    return (
        models,
        selection,
        {
            "all_twelve_models_checked": True,
            "scalar_stationarity": residuals,
            "development_selected_control": control,
            "chosen_lambda": chosen,
            "development_policy_source_records_checked": len(dev_sources)
            * len(POLICIES),
        },
    )


def check_test(root, cohorts, actual, models, selection, plan, raw):
    rows, sources = actual["test"]
    scores = scores_for(rows, models, selection["chosen_lambda"])
    expected = policies(rows, sources, scores)
    predictions_check(root / "results/test-predictions.jsonl.gz", rows, scores)
    recorded = read(root / "results/test-policy-sources.json")
    assert list(recorded) == list(POLICIES)
    same(recorded, {key: expected[key]["sources"] for key in POLICIES})
    primary = bootstrap(
        expected["extension"]["sources"],
        expected[selection["strongest_control"]]["sources"],
        plan["indices"],
    )
    same(
        read(root / "results/bootstrap-draws.json"), primary["draws"], "bootstrap.draws"
    )
    summary = read(root / "results/test-summary.json")
    curves = {
        str(fraction): {
            key: value["aggregate"]
            for key, value in policies(rows, sources, scores, fraction).items()
        }
        for fraction in [0.05, 0.1, 0.2, 0.3, 0.5]
    }
    assert list(summary["policies"]) == list(POLICIES) and list(
        summary["curves"]
    ) == list(curves)
    expected_summary = {
        "schema": "evidence-loom/test-summary-v1",
        "strongest_control": selection["strongest_control"],
        "chosen_lambda": selection["chosen_lambda"],
        "test_sources": len(sources),
        "test_units": len(rows),
        "policies": {key: expected[key]["aggregate"] for key in POLICIES},
        "primary": {key: value for key, value in primary.items() if key != "draws"},
        "curves": curves,
        "quality_counts": summary["quality_counts"],
        "gold_outside_units": sum(source["gold_outside_units"] for source in sources),
        "secondary": secondary(rows, sources, scores, expected),
    }
    quality_status = "skipped: raw metadata absent"
    if raw is not None:
        qualities = Counter(value for sid in cohorts["test"] for value in raw[3][sid])
        expected_summary["quality_counts"] = dict(sorted(qualities.items()))
        quality_status = (
            "passed: all 900 saved-output quality values independently counted"
        )
    else:
        assert type(summary["quality_counts"]) is dict
        assert all(
            type(key) is str and type(value) is int and value >= 0
            for key, value in summary["quality_counts"].items()
        )
        assert sum(summary["quality_counts"].values()) == 900
    same(summary, expected_summary, "test.summary")
    return {
        "primary_status": primary["status"],
        "test_policy_source_records_checked": len(sources) * len(POLICIES),
        "bootstrap_draws_checked": len(primary["draws"]),
        "undefined_bootstrap_draws": primary["undefined_draws"],
        "all_five_curves_checked": True,
        "all_secondary_auroc_generator_type_counts_checked": True,
        "quality_metadata_parity": quality_status,
    }


DEV_FILES = (
    "models.json",
    "selection.json",
    "fit-units.jsonl.gz",
    "development-units.jsonl.gz",
    "fit-sources.json",
    "development-sources.json",
    "development-policy-sources.json",
    "development-predictions.jsonl.gz",
)
TEST_FILES = (
    "test-units.jsonl.gz",
    "test-sources.json",
    "test-predictions.jsonl.gz",
    "test-policy-sources.json",
    "test-summary.json",
    "bootstrap-draws.json",
)


def artifact_hashes(root, names):
    result = {}
    for name in names:
        path = root / "results" / name
        assert not path.is_symlink()
        result["results/" + name] = sha(path)
    return result


def check_development_lock(root, frozen_hash, require_seal):
    path = root / "results/development-lock.json"
    lock = read(path)
    required = {"schema", "freeze_sha256", "files"}
    assert required <= set(lock) <= required | {"independent_validation"}
    assert lock["schema"] == "evidence-loom/development-lock-v1"
    assert lock["freeze_sha256"] == frozen_hash
    expected = artifact_hashes(root, DEV_FILES)
    same(
        lock["files"],
        [{"path": name, "sha256": digest} for name, digest in expected.items()],
    )
    seal = lock.get("independent_validation")
    assert not require_seal or seal is not None, "Missing independent development seal"
    if seal is not None:
        assert set(seal) == {"path", "sha256"}
        assert seal["path"] == "results/development-validation.json"
        report_path = root / seal["path"]
        assert not report_path.is_symlink() and sha(report_path) == seal["sha256"]
        report = read(report_path)
        assert report["passed"] is True and report["phase"] == "development"
        assert (
            report["freeze_sha256"] == frozen_hash and report["artifacts"] == expected
        )
        assert report["raw_source_parity"]["status"] == "passed"
    if require_seal:
        for name in (
            "results/development-lock.json",
            "results/development-validation.json",
        ):
            committed = subprocess.run(
                ["git", "show", "HEAD:" + name],
                cwd=root,
                capture_output=True,
                check=True,
            ).stdout
            assert committed == (root / name).read_bytes(), (
                "Uncommitted development gate: " + name
            )
    result = {
        "independent_report_sealed": seal is not None,
        "development_gate_committed_checked": require_seal,
    }
    if require_seal:
        result["development_lock_sha256"] = sha(path)
    return result


def check_fit_failure(root, frozen_hash, fit_rows):
    path = root / "results/fit-failure.json"
    failure = read(path)
    assert set(failure) == {"status", "reason", "frozen_sha256", "completed_models"}
    assert (
        failure["status"] == "inconclusive" and failure["frozen_sha256"] == frozen_hash
    )
    assert type(failure["reason"]) is str and failure["reason"]
    completed = failure["completed_models"]
    assert type(completed) is dict and list(completed) == list(KINDS[: len(completed)])
    residuals = {}
    for index, (kind, models) in enumerate(completed.items()):
        assert type(models) is dict and list(models) == list(LAMBDA_KEYS[: len(models)])
        if index < len(completed) - 1:
            assert len(models) == len(LAMBDA_KEYS)
        residuals[kind] = {
            key: validate_model(model, fit_rows, kind, key)
            for key, model in models.items()
        }
    for name in ("models.json", "selection.json", "development-lock.json") + TEST_FILES:
        assert not (root / "results" / name).exists(), (
            "Fit failure coexists with completed/rescued study"
        )
    return {
        "status": "inconclusive_fit_failure",
        "fit_failure_sha256": sha(path),
        "completed_models_checked": sum(len(models) for models in completed.values()),
        "scalar_stationarity": residuals,
        "held_out_outcomes_checked": False,
    }


def validate(root, phase, raw_directory=None, require_raw=False):
    assert phase in ("development", "test")
    root = Path(root)
    frozen_hash, absent_private = freeze_check(root)
    cohorts = read(root / "results/cohorts.json")
    check_cohorts(cohorts)
    plan = read(root / "results/bootstrap-plan.json")
    check_plan(plan, cohorts["test"])
    raw = load_raw(
        Path(raw_directory) if raw_directory is not None else root / "data/ragtruth"
    )
    assert not require_raw or raw is not None, (
        "Local validation requires pinned raw source parity"
    )
    failed_fit = (root / "results/fit-failure.json").exists()
    gate = (
        {} if failed_fit else check_development_lock(root, frozen_hash, phase == "test")
    )
    splits = (
        ("fit", "development")
        if phase == "development" or failed_fit
        else ("fit", "development", "test")
    )
    actual = {}
    for split in splits:
        rows = read_rows(root / ("results/" + split + "-units.jsonl.gz"))
        sources = read(root / ("results/" + split + "-sources.json"))
        validate_units(rows, sources, cohorts[split])
        actual[split] = rows, sources
    source_report = raw_parity(raw, cohorts, splits, actual)
    if failed_fit:
        report = check_fit_failure(root, frozen_hash, actual["fit"][0])
        names = (
            "fit-units.jsonl.gz",
            "development-units.jsonl.gz",
            "fit-sources.json",
            "development-sources.json",
            "fit-failure.json",
        )
        return {
            "passed": False,
            "phase": phase,
            "freeze_sha256": frozen_hash,
            "artifacts": artifact_hashes(root, names),
            "raw_source_parity": source_report,
            "frozen_private_inputs_absent": absent_private,
            **report,
        }
    models, selection, report = check_development(root, cohorts, actual)
    if phase == "test":
        report.update(check_test(root, cohorts, actual, models, selection, plan, raw))
    names = DEV_FILES + (TEST_FILES if phase == "test" else ())
    artifacts = artifact_hashes(root, names)
    return {
        "passed": True,
        "phase": phase,
        "freeze_sha256": frozen_hash,
        "artifacts": artifacts,
        "raw_source_parity": source_report,
        "frozen_private_inputs_absent": absent_private,
        "source_groups_checked": {split: len(actual[split][1]) for split in splits},
        "units_checked": {split: len(actual[split][0]) for split in splits},
        "numeric_absolute_tolerance": ATOL,
        "numeric_relative_tolerance": RTOL,
        "stationarity_limit": STATIONARITY_LIMIT,
        **gate,
        **report,
        "scope": "Independent scalar fit/scaling/prediction, exact manifest/queue/budget/gold/count and summary reconstruction. Raw source parity is explicitly scoped; no optimizer, provider, native grouping or producer code was imported.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["development", "test"], required=True)
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--require-raw", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = validate(ROOT, args.phase, args.raw, args.require_raw)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(
        json.dumps(
            {
                key: report[key]
                for key in ("passed", "phase", "raw_source_parity", "primary_status")
                if key in report
            }
        )
    )
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
