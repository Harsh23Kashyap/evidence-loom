"""Input and annotation lanes are built separately before features are made."""

from collections import defaultdict
from pathlib import Path
import hashlib
import json

from .text import MODELS, passages
from .metrics import gold_intervals

REVISION = "c103204b9ce28d6bbad859304bf30de72b8ed8fe"
RAW_HASHES = {
    "source_info.jsonl": "0dffc26ea9f3c1c3d7c7e8336b56ef1646e3cec876edffcca3c9c624d12d578b",
    "response.jsonl": "e4c2e4ac24fff676d8984cc61c35d791612fadc58015335d97dd632375e18073",
}


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_qa(directory, gold_ids=()):
    directory = Path(directory)
    gold_ids = frozenset(gold_ids)
    for name, expected in RAW_HASHES.items():
        if file_hash(directory / name) != expected:
            raise ValueError("Pinned source hash differs: " + name)
    source_rows = [
        json.loads(line)
        for line in (directory / "source_info.jsonl").read_text().splitlines()
    ]
    responses = [
        json.loads(line)
        for line in (directory / "response.jsonl").read_text().splitlines()
    ]
    if len({s["source_id"] for s in source_rows}) != len(source_rows):
        raise ValueError("Duplicate source IDs")
    if len({r["id"] for r in responses}) != len(responses):
        raise ValueError("Duplicate response IDs")
    sources = {s["source_id"]: s for s in source_rows if s["task_type"] == "QA"}
    grouped = defaultdict(list)
    for row in responses:
        if row["source_id"] in sources:
            grouped[row["source_id"]].append(row)
    inputs, gold, metadata = {}, {}, {}
    for source_id, source in sources.items():
        records = sorted(grouped[source_id], key=lambda r: MODELS.index(r["model"]))
        if len(records) != 6 or tuple(r["model"] for r in records) != MODELS:
            raise ValueError("Wrong generator group: " + source_id)
        splits = {r["split"] for r in records}
        if len(splits) != 1 or not splits <= {"train", "test"}:
            raise ValueError("Mixed or invalid official split: " + source_id)
        # This mapping is the only object accepted by the feature producer.
        inputs[source_id] = {
            "passages": passages(source["source_info"]["passages"]),
            "answers": [(r["model"], r["response"]) for r in records],
            "response_ids": [r["id"] for r in records],
        }
        if source_id in gold_ids:
            gold[source_id] = [
                {
                    "primary": gold_intervals(r["response"], r["labels"]),
                    "without_implicit": gold_intervals(
                        r["response"], r["labels"], True
                    ),
                    "types": {
                        kind: gold_intervals(
                            r["response"],
                            [a for a in r["labels"] if a["label_type"] == kind],
                        )
                        for kind in sorted({a["label_type"] for a in r["labels"]})
                    },
                }
                for r in records
            ]
        metadata[source_id] = {
            "official_split": next(iter(splits)),
            "quality": [r["quality"] for r in records],
        }
    if len(inputs) != 989:
        raise ValueError("Unexpected QA source count")
    return inputs, gold, metadata


def cohort_order(ids):
    return sorted(
        ids,
        key=lambda value: (
            hashlib.sha256(("evidence-loom-v1|" + value).encode()).hexdigest(),
            value,
        ),
    )


def make_cohorts(metadata):
    train = cohort_order(
        [s for s, row in metadata.items() if row["official_split"] == "train"]
    )
    test = cohort_order(
        [s for s, row in metadata.items() if row["official_split"] == "test"]
    )
    if len(train) != 839 or len(test) != 150:
        raise ValueError("Official split changed")
    return {
        "schema": "evidence-loom/cohorts-v1",
        "revision": REVISION,
        "order": "sha256(evidence-loom-v1|source_id), then source_id string",
        "fit": train[:587],
        "development": train[587:],
        "test": test,
    }
