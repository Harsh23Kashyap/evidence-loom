"""Frozen development selection and held-out review replay."""

from pathlib import Path
import argparse
import gzip
import json
import subprocess

import numpy as np

from .data import read_qa, file_hash
from .descriptive import describe
from .metrics import assess, intersect_length
from .model import LAMBDAS, fit, predict
from .queue import CONTROL_KEYS, aggregate, counts, heuristic_scores, order
from .text import feature_group

ROOT = Path(__file__).resolve().parents[1]
FRACTIONS = (0.05, 0.1, 0.2, 0.3, 0.5)
KINDS = ("evidence", "extension", "variation")


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def write_rows(path, rows):
    raw = b"".join(
        (json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n").encode()
        for row in rows
    )
    path.write_bytes(gzip.compress(raw, mtime=0))


def matrix(rows, kind):
    return [
        r["evidence"] + r["model"]
        if kind == "evidence"
        else r["evidence"] + r["variation"] + r["model"]
        if kind == "extension"
        else r["variation"] + r["model"]
        for r in rows
    ]


def materialize(inputs, gold, source_ids):
    rows, sources = [], []
    for sid in source_ids:
        item, annotations = inputs[sid], gold[sid]
        local = feature_group(item["passages"], item["answers"])
        total = sum(sum(b - a for a, b in ann["primary"]) for ann in annotations)
        without = sum(
            sum(b - a for a, b in ann["without_implicit"]) for ann in annotations
        )
        source = {
            "source_id": sid,
            "response_ids": item["response_ids"],
            "gold_total": total,
            "without_implicit_total": without,
            "all_chars": sum(len(t) for _, t in item["answers"]),
            "response_chars": [len(t) for _, t in item["answers"]],
            "gold_by_response": [
                sum(b - a for a, b in a["primary"]) for a in annotations
            ],
        }
        for row in local:
            a = row["answer_index"]
            span = [[row["start"], row["end"]]]
            ann = annotations[a]
            row.update(
                {
                    "source_id": sid,
                    "response_id": item["response_ids"][a],
                    "gold_chars": intersect_length(span, ann["primary"]),
                    "gold_without_implicit_chars": intersect_length(
                        span, ann["without_implicit"]
                    ),
                    "gold_type_chars": {
                        k: intersect_length(span, intervals)
                        for k, intervals in ann["types"].items()
                    },
                }
            )
        source["gold_outside_units"] = total - sum(r["gold_chars"] for r in local)
        sources.append(source)
        rows.extend(local)
    return rows, sources


def group_rows(rows, sources):
    grouped = {s["source_id"]: [] for s in sources}
    for i, row in enumerate(rows):
        grouped[row["source_id"]].append(i)
    return grouped


def predictions(models, chosen, rows):
    scores = {
        key: heuristic_scores(rows, key)
        for key in CONTROL_KEYS
        if key not in ("answer", "evidence")
    }
    for kind in KINDS:
        scores[kind] = predict(models[kind][chosen[kind]], matrix(rows, kind)).tolist()
    scores["answer"] = scores["evidence"]
    return scores


def evaluate(rows, sources, scores, fraction=0.2):
    grouped = group_rows(rows, sources)
    results = {key: [] for key in scores}
    for source in sources:
        ids = grouped[source["source_id"]]
        local = [rows[i] for i in ids]
        for key, all_scores in scores.items():
            local_scores = [all_scores[i] for i in ids]
            ordering = order(local, key, local_scores)
            results[key].append(
                {
                    "source_id": source["source_id"],
                    **counts(local, ordering, source, fraction),
                }
            )
    return {
        key: {"aggregate": aggregate(records), "sources": records}
        for key, records in results.items()
    }


def freeze_valid():
    path = ROOT / "results/scientific-freeze.json"
    if not path.exists():
        raise ValueError("Scientific freeze is required before real scoring")
    freeze = json.loads(path.read_text())
    for record in freeze["files"]:
        if file_hash(ROOT / record["path"]) != record["sha256"]:
            raise ValueError("Scientific freeze mismatch: " + record["path"])
    for record in freeze["private_inputs"]:
        if file_hash(ROOT / record["path"]) != record["sha256"]:
            raise ValueError("Private source freeze mismatch: " + record["path"])
    return file_hash(path)


def development():
    freeze_sha = freeze_valid()
    cohorts = json.loads((ROOT / "results/cohorts.json").read_text())
    allowed = cohorts["fit"] + cohorts["development"]
    inputs, gold, metadata = read_qa(ROOT / "data/ragtruth", allowed)
    fit_rows, fit_sources = materialize(inputs, gold, cohorts["fit"])
    dev_rows, dev_sources = materialize(inputs, gold, cohorts["development"])
    # Test annotations were not materialized, and no test features are made here.
    if set(gold) != set(allowed):
        raise ValueError("Annotation-lane split leak")
    write_rows(ROOT / "results/fit-units.jsonl.gz", fit_rows)
    write_rows(ROOT / "results/development-units.jsonl.gz", dev_rows)
    dump(ROOT / "results/fit-sources.json", fit_sources)
    dump(ROOT / "results/development-sources.json", dev_sources)
    models, choices, candidates = {}, {}, {}
    labels = [int(r["gold_chars"] > 0) for r in fit_rows]
    try:
        for kind in KINDS:
            models[kind], candidates[kind] = {}, []
            x = matrix(fit_rows, kind)
            for regularizer in LAMBDAS:
                key = str(regularizer)
                fitted = fit(x, labels, regularizer)
                models[kind][key] = fitted
                values = predict(fitted, matrix(dev_rows, kind)).tolist()
                report = evaluate(dev_rows, dev_sources, {kind: values})[kind][
                    "aggregate"
                ]
                candidates[kind].append({"lambda": regularizer, "key": key, **report})
            choices[kind] = min(
                candidates[kind], key=lambda r: (-r["gold_captured"], r["lambda"])
            )["key"]
    except (ArithmeticError, ValueError, np.linalg.LinAlgError) as error:
        dump(
            ROOT / "results/fit-failure.json",
            {
                "status": "inconclusive",
                "reason": str(error),
                "frozen_sha256": freeze_sha,
                "completed_models": models,
            },
        )
        raise
    dev_scores = predictions(models, choices, dev_rows)
    reports = evaluate(dev_rows, dev_sources, dev_scores)
    control = min(
        CONTROL_KEYS, key=lambda k: (-reports[k]["aggregate"]["gold_captured"], k)
    )
    selection = {
        "schema": "evidence-loom/selection-v1",
        "freeze_sha256": freeze_sha,
        "chosen_lambda": choices,
        "strongest_control": control,
        "selection_order": ["evidence lambda", "answer schedule", "strongest control"],
        "candidates": candidates,
        "development": {k: v["aggregate"] for k, v in reports.items()},
        "test_outcomes_observed": False,
    }
    dump(ROOT / "results/models.json", models)
    dump(ROOT / "results/selection.json", selection)
    dump(
        ROOT / "results/development-policy-sources.json",
        {k: v["sources"] for k, v in reports.items()},
    )
    write_rows(
        ROOT / "results/development-predictions.jsonl.gz",
        [
            {
                "source_id": r["source_id"],
                "response_id": r["response_id"],
                "start": r["start"],
                "scores": {key: values[i] for key, values in dev_scores.items()},
            }
            for i, r in enumerate(dev_rows)
        ],
    )
    paths = [
        "models.json",
        "selection.json",
        "fit-units.jsonl.gz",
        "development-units.jsonl.gz",
        "fit-sources.json",
        "development-sources.json",
        "development-policy-sources.json",
        "development-predictions.jsonl.gz",
    ]
    dump(
        ROOT / "results/development-lock.json",
        {
            "schema": "evidence-loom/development-lock-v1",
            "freeze_sha256": freeze_sha,
            "files": [
                {
                    "path": "results/" + name,
                    "sha256": file_hash(ROOT / "results" / name),
                }
                for name in paths
            ],
        },
    )
    print(
        json.dumps(
            {
                "status": "development complete; commit the development lock before held-out scoring",
                "strongest_control": control,
                "chosen_lambda": choices,
                "test_scored": False,
            },
            indent=2,
        )
    )


def validate_development_report(report, lock):
    expected = {record["path"]: record["sha256"] for record in lock["files"]}
    if report.get("passed") is not True or report.get("phase") != "development":
        raise ValueError("Independent development validation has not passed")
    if (
        report.get("freeze_sha256") != lock["freeze_sha256"]
        or report.get("artifacts") != expected
    ):
        raise ValueError(
            "Independent validation belongs to different scientific artifacts"
        )
    if report.get("raw_source_parity", {}).get("status") != "passed":
        raise ValueError(
            "Local raw-source validation is required before held-out scoring"
        )


def locked_selection():
    freeze_sha = freeze_valid()
    path = ROOT / "results/development-lock.json"
    lock = json.loads(path.read_text())
    if lock["freeze_sha256"] != freeze_sha:
        raise ValueError("Development lock belongs to another freeze")
    committed = subprocess.run(
        ["git", "show", "HEAD:results/development-lock.json"],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout
    if committed != path.read_bytes():
        raise ValueError("Development lock must be committed before test scoring")
    for record in lock["files"]:
        if file_hash(ROOT / record["path"]) != record["sha256"]:
            raise ValueError("Development artifact changed: " + record["path"])
    validation = lock.get("independent_validation")
    if (
        not validation
        or validation.get("path") != "results/development-validation.json"
    ):
        raise ValueError("Independent development report is not sealed")
    report_path = ROOT / validation["path"]
    if file_hash(report_path) != validation["sha256"]:
        raise ValueError("Independent development report changed after sealing")
    committed_report = subprocess.run(
        ["git", "show", "HEAD:" + validation["path"]],
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout
    if committed_report != report_path.read_bytes():
        raise ValueError(
            "Independent development report must be committed before test scoring"
        )
    validate_development_report(json.loads(report_path.read_text()), lock)
    selection = json.loads((ROOT / "results/selection.json").read_text())
    if selection["test_outcomes_observed"] is not False:
        raise ValueError("Invalid selection boundary")
    return selection


def bootstrap(test_report, control):
    plan = json.loads((ROOT / "results/bootstrap-plan.json").read_text())
    if (
        plan["seed"] != 20261128
        or plan["generator"] != "numpy.PCG64"
        or len(plan["indices"]) != 6000
    ):
        raise ValueError("Unexpected bootstrap plan")
    original = test_report["extension"]["sources"]
    baseline = test_report[control]["sources"]
    if [r["source_id"] for r in original] != plan["test_source_ids"]:
        raise ValueError("Bootstrap source order differs")
    if [r["source_id"] for r in baseline] != plan["test_source_ids"] or any(
        a["gold_total"] != b["gold_total"] for a, b in zip(original, baseline)
    ):
        raise ValueError("Paired bootstrap comparison/source denominators differ")
    indices = np.asarray(plan["indices"], dtype=np.int64)
    if indices.shape != (6000, 150) or np.min(indices) < 0 or np.max(indices) >= 150:
        raise ValueError("Invalid bootstrap index matrix")
    proposed = np.asarray([r["gold_captured"] for r in original], dtype=np.int64)
    comparison = np.asarray([r["gold_captured"] for r in baseline], dtype=np.int64)
    denominator = np.asarray([r["gold_total"] for r in original], dtype=np.int64)
    totals = denominator[indices].sum(axis=1)
    numerator = proposed[indices].sum(axis=1) - comparison[indices].sum(axis=1)
    undefined = np.flatnonzero(totals == 0).tolist()
    point = (
        (int(proposed.sum()) - int(comparison.sum())) / int(denominator.sum())
        if denominator.sum()
        else None
    )
    draws = [int(n) / int(d) if d else None for n, d in zip(numerator, totals)]
    if undefined:
        return {
            "status": "inconclusive",
            "delta": point,
            "ci95": None,
            "undefined_draws": len(undefined),
            "undefined_indices": undefined,
            "draws": draws,
        }
    interval = np.quantile(draws, [0.025, 0.975], method="linear").tolist()
    return {
        "status": assess(point, interval[0], interval[1]),
        "delta": point,
        "ci95": interval,
        "undefined_draws": 0,
        "undefined_indices": [],
        "draws": draws,
    }


def heldout():
    selection = locked_selection()
    cohorts = json.loads((ROOT / "results/cohorts.json").read_text())
    inputs, gold, metadata = read_qa(ROOT / "data/ragtruth", cohorts["test"])
    if set(gold) != set(cohorts["test"]):
        raise ValueError("Test annotation lane mismatch")
    rows, sources = materialize(inputs, gold, cohorts["test"])
    models = json.loads((ROOT / "results/models.json").read_text())
    scores = predictions(models, selection["chosen_lambda"], rows)
    reports = evaluate(rows, sources, scores)
    intervals = bootstrap(reports, selection["strongest_control"])
    write_rows(ROOT / "results/test-units.jsonl.gz", rows)
    dump(ROOT / "results/test-sources.json", sources)
    write_rows(
        ROOT / "results/test-predictions.jsonl.gz",
        [
            {
                "source_id": r["source_id"],
                "response_id": r["response_id"],
                "start": r["start"],
                "scores": {key: values[i] for key, values in scores.items()},
            }
            for i, r in enumerate(rows)
        ],
    )
    dump(
        ROOT / "results/test-policy-sources.json",
        {k: v["sources"] for k, v in reports.items()},
    )
    curves = {
        str(f): {
            k: v["aggregate"] for k, v in evaluate(rows, sources, scores, f).items()
        }
        for f in FRACTIONS
    }
    summary = {
        "schema": "evidence-loom/test-summary-v1",
        "strongest_control": selection["strongest_control"],
        "chosen_lambda": selection["chosen_lambda"],
        "test_sources": len(sources),
        "test_units": len(rows),
        "policies": {k: v["aggregate"] for k, v in reports.items()},
        "primary": {k: v for k, v in intervals.items() if k != "draws"},
        "curves": curves,
        "quality_counts": {
            q: sum(
                q == value
                for sid in cohorts["test"]
                for value in metadata[sid]["quality"]
            )
            for q in sorted(
                {q for sid in cohorts["test"] for q in metadata[sid]["quality"]}
            )
        },
        "gold_outside_units": sum(s["gold_outside_units"] for s in sources),
    }
    summary["secondary"] = describe(
        rows, sources, scores, {k: v["sources"] for k, v in reports.items()}
    )
    dump(ROOT / "results/test-summary.json", summary)
    dump(ROOT / "results/bootstrap-draws.json", intervals["draws"])
    print(
        json.dumps(
            {
                "status": "held-out scoring complete",
                "primary": summary["primary"],
                "test_sources": len(sources),
                "test_units": len(rows),
            },
            indent=2,
        )
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["development", "test"])
    args = parser.parse_args()
    development() if args.phase == "development" else heldout()


if __name__ == "__main__":
    main()
