"""Authored scalar/Unicode/corruption fixtures; no released outcomes are scored."""

import copy
import gzip
import json
import math
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts import check_results as check


def authored_units():
    rows = []
    for answer in range(2):
        for unit in range(2):
            positive = (answer + unit) % 2 == 1
            rows.append(
                {
                    "answer_index": answer,
                    "unit_index": unit,
                    "start": unit * 5,
                    "end": unit * 5 + 4,
                    "evidence": [1 / 3, 0.5, 0.25, 0.0, (unit + 0.5) / 2, math.log(2)],
                    "variation": [0.5, 0.25, 0.2],
                    "model": [float(index == answer) for index in range(6)],
                    "source_id": "authored",
                    "response_id": "r" + str(answer),
                    "gold_chars": 4 if positive else 0,
                    "gold_without_implicit_chars": 0,
                    "gold_type_chars": {"AuthoredUnsupported": 4 if positive else 0},
                }
            )
    source = {
        "source_id": "authored",
        "response_ids": ["r" + str(index) for index in range(6)],
        "gold_total": 8,
        "without_implicit_total": 0,
        "all_chars": 18,
        "response_chars": [9, 9, 0, 0, 0, 0],
        "gold_by_response": [4, 4, 0, 0, 0, 0],
        "gold_outside_units": 0,
    }
    return rows, source


def stationary_model(kind, key="0.1"):
    # Every feature is balanced between positive and negative units. Fractional
    # constant columns have scale1; no optimizer is used to construct this fit.
    evidence_mean = [1 / 3, 0.5, 0.25, 0.0, 0.5, math.log(2)]
    evidence_scale = [1.0, 1.0, 1.0, 1.0, 0.25, 1.0]
    variation_mean, variation_scale = [0.5, 0.25, 0.2], [1.0, 1.0, 1.0]
    prefix_mean = (
        evidence_mean
        if kind == "evidence"
        else evidence_mean + variation_mean
        if kind == "extension"
        else variation_mean
    )
    prefix_scale = (
        evidence_scale
        if kind == "evidence"
        else evidence_scale + variation_scale
        if kind == "extension"
        else variation_scale
    )
    mean = prefix_mean + [0.5, 0.5, 0.0, 0.0, 0.0, 0.0]
    scale = prefix_scale + [0.5, 0.5, 1.0, 1.0, 1.0, 1.0]
    return {
        "lambda": float(key),
        "mean": mean,
        "scale": scale,
        "weights": [0.0] * (len(mean) + 1),
        "objective": math.log(2),
        "gradient_inf": 0.0,
        "iterations": 0,
        "n_fit_units": 4,
    }


class ScalarModelTests(unittest.TestCase):
    def test_all_three_closed_form_model_schemas_and_fractional_constant(self):
        rows, _ = authored_units()
        for kind in check.KINDS:
            for key in check.LAMBDA_KEYS:
                model = stationary_model(kind, key)
                self.assertLessEqual(
                    check.validate_model(model, rows, kind, key),
                    check.STATIONARITY_LIMIT,
                )
                self.assertEqual(check.model_scores(model, rows, kind), [0.5] * 4)

    def test_stationarity_is_checked_even_when_reported_objective_and_gradient_match(
        self,
    ):
        rows, _ = authored_units()
        model = stationary_model("evidence")
        model["weights"][0] = 0.2
        model["objective"] = math.log1p(math.exp(0.2)) - 0.1
        model["gradient_inf"] = 1 / (1 + math.exp(-0.2)) - 0.5
        with self.assertRaises(AssertionError):
            check.validate_model(model, rows, "evidence", "0.1")

    def test_changed_fit_labels_scaler_and_lambda_are_not_trusted(self):
        rows, _ = authored_units()
        for name in ["label", "mean", "scale", "lambda", "nan", "boolean"]:
            altered_rows, model = copy.deepcopy(rows), stationary_model("evidence")
            if name == "label":
                altered_rows[0]["gold_chars"] = 1
            elif name in ("mean", "scale"):
                model[name][0] += 0.1
            elif name == "lambda":
                model["lambda"] = 1.0
            elif name == "nan":
                model["weights"][0] = math.nan
            else:
                model["weights"][0] = True
            with self.subTest(name=name), self.assertRaises(AssertionError):
                check.validate_model(model, altered_rows, "evidence", "0.1")


class SourceAndManifestTests(unittest.TestCase):
    def test_unicode_codepoint_boundaries_and_union_masks(self):
        text = "  A😀 has 3.14 units.\nCafé stays open!  Yes?\n "
        spans = check.sentence_spans(text)
        self.assertEqual(
            [text[a:b] for a, b in spans],
            ["A😀 has 3.14 units.", "Café stays open!", "Yes?"],
        )
        self.assertEqual(spans[0][0], 2)
        labels = [
            {
                "start": 2,
                "end": 4,
                "text": "A😀",
                "label_type": "Authored",
                "implicit_true": True,
            },
            {"start": 3, "end": 6, "text": text[3:6], "label_type": "Authored"},
        ]
        primary, strict, kinds = check.annotation_masks(text, labels)
        self.assertEqual(sum(primary), 4)
        self.assertEqual(sum(strict), 3)
        self.assertEqual(sum(kinds["Authored"]), 4)
        bad = copy.deepcopy(labels)
        bad[0]["text"] = "wrong"
        with self.assertRaises(AssertionError):
            check.annotation_masks(text, bad)
        self.assertEqual(check.sentence_spans(" \n\r "), [])

    def test_raw_features_do_not_depend_on_annotation_or_quality_metadata(self):
        text = "Moon fish cost 9."
        source = {
            "source_info": {
                "passages": "passage 1:Sun birds cost 2.\npassage 2:Sun birds cost 2.\npassage 3:Sun birds cost 2."
            }
        }
        records = [
            {
                "id": "r" + str(index),
                "model": model,
                "response": text,
                "labels": [],
                "quality": "authored",
            }
            for index, model in enumerate(check.MODELS)
        ]
        original, metadata = check.raw_group("authored", source, records)
        changed = copy.deepcopy(records)
        changed[0]["labels"] = [
            {"start": 0, "end": 4, "text": "Moon", "label_type": "Authored"}
        ]
        changed[0]["quality"] = "changed"
        revised, revised_metadata = check.raw_group("authored", source, changed)
        self.assertEqual(metadata["gold_total"], 0)
        self.assertEqual(revised_metadata["gold_total"], 4)
        for a, b in zip(original, revised, strict=True):
            for key in ["evidence", "variation", "model", "start", "end"]:
                self.assertEqual(a[key], b[key])
        self.assertEqual(original[0]["variation"][:2], [0.0, 0.0])
        self.assertGreater(original[0]["variation"][2], 0)

    def test_exact_manifest_rejects_duplicate_missing_reordered_offset_and_onehot_rows(
        self,
    ):
        rows, source = authored_units()
        check.validate_units(rows, [source], ["authored"])
        for name in [
            "duplicate",
            "missing",
            "reordered",
            "offset",
            "onehot",
            "gold",
            "boolean_index",
        ]:
            changed = copy.deepcopy(rows)
            if name == "duplicate":
                changed.append(copy.deepcopy(changed[0]))
            elif name == "missing":
                changed.pop(0)
            elif name == "reordered":
                changed[0], changed[1] = changed[1], changed[0]
            elif name == "offset":
                changed[1]["start"] = 0
            elif name == "onehot":
                changed[0]["model"] = [0.0] * 6
            elif name == "boolean_index":
                changed[1]["unit_index"] = True
            else:
                changed[0]["gold_without_implicit_chars"] = 1
            with self.subTest(name=name), self.assertRaises(AssertionError):
                check.validate_units(changed, [source], ["authored"])
        repeated_source = {**source, "source_id": "second"}
        with self.assertRaisesRegex(AssertionError, "Response IDs repeat"):
            check.validate_units(
                rows, [source, repeated_source], ["authored", "second"]
            )

    def test_absent_raw_is_explicit_and_partial_raw_is_an_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            self.assertIsNone(check.load_raw(folder))
            report = check.raw_parity(None, {}, (), {})
            self.assertEqual(report["status"], "skipped")
            (folder / "response.jsonl").write_text("")
            with self.assertRaises(AssertionError):
                check.load_raw(folder)

    def test_duplicate_json_keys_and_nonfinite_literals_are_rejected(self):
        for value in ['{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}']:
            with self.assertRaises(AssertionError):
                check.loads(value)
        with self.assertRaises(AssertionError):
            check.same({"count": True}, {"count": 1})


class PolicyAndBootstrapTests(unittest.TestCase):
    def test_ranking_only_quantization_preserves_raw_values_and_exact_boundaries(self):
        rows, _ = authored_units()
        raw = [0.5, 0.50000000004, 0.50000000006, 0.4]
        original = list(raw)
        for policy in [
            "hash",
            "long",
            "late",
            "evidence",
            "extension",
            "variation",
            "context_novelty",
            "char_distance",
        ]:
            self.assertEqual(check.queue_order(rows, raw, policy), [2, 0, 1, 3])
        self.assertEqual(raw, original)
        self.assertEqual(
            check.queue_order(rows, [0.5, 0.5, 0.50000000004, 0.5], "answer"),
            [0, 1, 2, 3],
        )
        self.assertEqual(check.auc([True, False], [0.50000000004, 0.5]), 0.5)
        self.assertEqual(check.auc([True, False], [0.50000000006, 0.5]), 1.0)
        self.assertEqual(check.ranking_risk(1 / 2048), 0.0004882812)
        self.assertEqual(check.ranking_risk(3 / 2048), 0.0014648438)
        self.assertNotEqual(
            check.ranking_risk(0.500000000049), check.ranking_risk(0.500000000051)
        )

    def test_exact_budget_ties_and_answer_order(self):
        rows, source = authored_units()
        self.assertEqual(check.queue_order(rows, [0.5] * 4, "evidence"), [0, 1, 2, 3])
        self.assertEqual(
            check.queue_order(rows, [0.1, 0.2, 0.8, 0.3], "answer"), [2, 3, 0, 1]
        )
        models = {kind: {"0.1": stationary_model(kind)} for kind in check.KINDS}
        chosen = {kind: "0.1" for kind in check.KINDS}
        scores = check.scores_for(rows, models, chosen)
        report = check.policies(rows, [source], scores)
        self.assertEqual(report["late"]["sources"][0]["selected_units"], [1])
        self.assertEqual(report["late"]["aggregate"]["gold_captured"], 4)
        self.assertEqual(report["evidence"]["aggregate"]["gold_captured"], 0)
        empty = {
            **source,
            "gold_total": 0,
            "gold_by_response": [0] * 6,
            "gold_outside_units": 0,
        }
        result = check.policies([], [empty], {key: [] for key in check.POLICIES})
        self.assertTrue(
            all(value["aggregate"]["review_units"] == 0 for value in result.values())
        )

    def test_predictions_require_every_ordered_finite_policy_and_unit(self):
        rows, _ = authored_units()
        scores = {key: [0.5] * 4 for key in check.POLICIES}
        expected = [
            {
                "source_id": row["source_id"],
                "response_id": row["response_id"],
                "start": row["start"],
                "scores": {key: 0.5 for key in check.POLICIES},
            }
            for row in rows
        ]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "authored.jsonl.gz"

            def write(value):
                path.write_bytes(
                    gzip.compress(
                        b"".join((json.dumps(row) + "\n").encode() for row in value)
                    )
                )

            write(expected)
            check.predictions_check(path, rows, scores)
            for name in ["missing", "extra_policy", "reverse_policy", "nonfinite"]:
                altered = copy.deepcopy(expected)
                if name == "missing":
                    altered.pop()
                elif name == "extra_policy":
                    altered[0]["scores"]["unknown"] = 0.5
                elif name == "reverse_policy":
                    altered[0]["scores"] = dict(
                        reversed(list(altered[0]["scores"].items()))
                    )
                else:
                    altered[0]["scores"]["evidence"] = math.inf
                write(altered)
                with self.subTest(name=name), self.assertRaises(AssertionError):
                    check.predictions_check(path, rows, scores)

    def test_bootstrap_preserves_undefined_positions_and_does_not_use_unpaired_sources(
        self,
    ):
        primary = [
            {
                "source_id": str(index),
                "gold_total": int(index == 0),
                "gold_captured": int(index == 0),
            }
            for index in range(150)
        ]
        baseline = [{**row, "gold_captured": 0} for row in primary]
        indices = [[1] * 150] + [[0] * 150 for _ in range(5999)]
        result = check.bootstrap(primary, baseline, indices)
        self.assertEqual(result["status"], "inconclusive")
        self.assertEqual(result["undefined_indices"], [0])
        self.assertIsNone(result["draws"][0])
        self.assertEqual(result["draws"][1:], [1.0] * 5999)
        altered = copy.deepcopy(baseline)
        altered[0]["gold_total"] = 2
        with self.assertRaises(AssertionError):
            check.bootstrap(primary, altered, indices)

    def test_primary_minimum_gain_and_zero_lower_bound(self):
        primary = [
            {"source_id": str(index), "gold_total": 20, "gold_captured": 1}
            for index in range(150)
        ]
        baseline = [{**row, "gold_captured": 0} for row in primary]
        self.assertEqual(
            check.bootstrap(primary, baseline, [list(range(150))] * 6000)["status"],
            "met",
        )
        primary = [
            {**row, "gold_captured": 20 if index < 8 else 0}
            for index, row in enumerate(primary)
        ]
        self.assertEqual(
            check.bootstrap(primary, baseline, [[8] * 150] * 6000)["status"], "missed"
        )

    def test_complete_pcg64_plan_rejects_seed_boolean_and_draw_corruption(self):
        from numpy.random import Generator, PCG64

        ids = ["authored-" + str(i) for i in range(150)]
        plan = {
            "schema": "evidence-loom/bootstrap-v1",
            "seed": 20261128,
            "generator": "numpy.PCG64",
            "test_source_ids": ids,
            "indices": Generator(PCG64(20261128))
            .integers(0, 150, size=(6000, 150))
            .tolist(),
        }
        check.check_plan(plan, ids)
        for name in ["seed", "boolean", "draw", "short", "order"]:
            changed = copy.deepcopy(plan)
            if name == "seed":
                changed["seed"] += 1
            elif name == "boolean":
                changed["indices"][0][0] = True
            elif name == "draw":
                changed["indices"][0][0] = (changed["indices"][0][0] + 1) % 150
            elif name == "short":
                changed["indices"].pop()
            else:
                changed["test_source_ids"].reverse()
            with self.subTest(name=name), self.assertRaises(AssertionError):
                check.check_plan(changed, ids)

    def test_pairwise_auc_handles_ties_and_single_class(self):
        self.assertEqual(check.auc([True, False], [0.5, 0.5]), 0.5)
        self.assertEqual(check.auc([True, False], [0.9, 0.1]), 1.0)
        self.assertIsNone(check.auc([False, False], [0.9, 0.1]))


class ArtifactGateTests(unittest.TestCase):
    def write_json(self, path, value):
        path.write_text(json.dumps(value, allow_nan=False) + "\n")

    def test_development_gate_binds_exact_files_report_and_committed_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            results = root / "results"
            results.mkdir()
            for name in check.DEV_FILES:
                (results / name).write_bytes(("authored " + name).encode())
            artifacts = check.artifact_hashes(root, check.DEV_FILES)
            lock = {
                "schema": "evidence-loom/development-lock-v1",
                "freeze_sha256": "f" * 64,
                "files": [
                    {"path": name, "sha256": digest}
                    for name, digest in artifacts.items()
                ],
            }
            lock_path = results / "development-lock.json"
            self.write_json(lock_path, lock)
            self.assertFalse(
                check.check_development_lock(root, "f" * 64, False)[
                    "independent_report_sealed"
                ]
            )
            with self.assertRaises(AssertionError):
                check.check_development_lock(root, "f" * 64, True)
            report = {
                "passed": True,
                "phase": "development",
                "freeze_sha256": "f" * 64,
                "artifacts": artifacts,
                "raw_source_parity": {"status": "passed"},
            }
            report_path = results / "development-validation.json"
            self.write_json(report_path, report)
            lock["independent_validation"] = {
                "path": "results/development-validation.json",
                "sha256": check.sha(report_path),
            }
            self.write_json(lock_path, lock)
            for args in [
                ["init", "-q"],
                ["config", "user.name", "Authored Fixture"],
                ["config", "user.email", "fixture@example.invalid"],
            ]:
                subprocess.run(
                    ["git", *args], cwd=root, check=True, capture_output=True
                )
            with self.assertRaises(subprocess.CalledProcessError):
                check.check_development_lock(root, "f" * 64, True)
            subprocess.run(
                ["git", "add", "results"], cwd=root, check=True, capture_output=True
            )
            subprocess.run(
                ["git", "commit", "-qm", "Author validation fixture"],
                cwd=root,
                check=True,
                capture_output=True,
            )
            self.assertTrue(
                check.check_development_lock(root, "f" * 64, True)[
                    "development_gate_committed_checked"
                ]
            )
            for field in ["passed", "phase", "freeze", "artifacts", "raw"]:
                changed = copy.deepcopy(report)
                if field == "passed":
                    changed["passed"] = 1
                elif field == "phase":
                    changed["phase"] = "test"
                elif field == "freeze":
                    changed["freeze_sha256"] = "e" * 64
                elif field == "artifacts":
                    changed["artifacts"].pop(next(iter(changed["artifacts"])))
                else:
                    changed["raw_source_parity"]["status"] = "skipped"
                self.write_json(report_path, changed)
                lock["independent_validation"]["sha256"] = check.sha(report_path)
                self.write_json(lock_path, lock)
                with self.subTest(field=field), self.assertRaises(AssertionError):
                    check.check_development_lock(root, "f" * 64, True)
            self.write_json(report_path, report)
            lock["independent_validation"]["sha256"] = check.sha(report_path)
            self.write_json(lock_path, lock)
            with lock_path.open("a") as stream:
                stream.write(" ")
            with self.assertRaisesRegex(AssertionError, "Uncommitted development gate"):
                check.check_development_lock(root, "f" * 64, True)
            self.write_json(lock_path, lock)
            lock["files"].reverse()
            self.write_json(lock_path, lock)
            with self.assertRaises(AssertionError):
                check.check_development_lock(root, "f" * 64, False)

    def test_freeze_checks_checker_plans_private_absence_and_actual_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            names = [
                "PROTOCOL.md",
                "scripts/check_results.py",
                "tests/test_validation.py",
                "results/cohorts.json",
                "results/bootstrap-plan.json",
            ]
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("authored prospective " + name)
            freeze = {
                "files": [
                    {"path": name, "sha256": check.sha(root / name)} for name in names
                ],
                "private_inputs": [{"path": "data/omitted.jsonl", "sha256": "f" * 64}],
            }
            path = root / "results/scientific-freeze.json"
            self.write_json(path, freeze)
            self.assertEqual(check.freeze_check(root)[1], ["data/omitted.jsonl"])
            changed = copy.deepcopy(freeze)
            changed["files"].pop(1)
            self.write_json(path, changed)
            with self.assertRaises(AssertionError):
                check.freeze_check(root)
            self.write_json(path, freeze)
            (root / names[1]).write_text("changed after freeze")
            with self.assertRaisesRegex(
                AssertionError, "Frozen scientific bytes changed"
            ):
                check.freeze_check(root)

    def test_failed_grid_is_retained_as_inconclusive_without_rescued_results(self):
        rows, _ = authored_units()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "results").mkdir()
            failure = {
                "status": "inconclusive",
                "reason": "Authored optimizer stop",
                "frozen_sha256": "f" * 64,
                "completed_models": {
                    "evidence": {"0.001": stationary_model("evidence", "0.001")}
                },
            }
            path = root / "results/fit-failure.json"
            self.write_json(path, failure)
            report = check.check_fit_failure(root, "f" * 64, rows)
            self.assertEqual(report["status"], "inconclusive_fit_failure")
            self.assertEqual(report["completed_models_checked"], 1)
            self.assertFalse(report["held_out_outcomes_checked"])
            for field in ["freeze", "reason", "kind", "lambda", "skipped"]:
                changed = copy.deepcopy(failure)
                if field == "freeze":
                    changed["frozen_sha256"] = "e" * 64
                elif field == "reason":
                    changed["reason"] = ""
                elif field == "kind":
                    changed["completed_models"] = {"extension": {}}
                elif field == "lambda":
                    changed["completed_models"]["evidence"] = {
                        "0.1": stationary_model("evidence", "0.1")
                    }
                else:
                    changed["completed_models"]["extension"] = {}
                self.write_json(path, changed)
                with self.subTest(field=field), self.assertRaises(AssertionError):
                    check.check_fit_failure(root, "f" * 64, rows)
            self.write_json(path, failure)
            (root / "results/selection.json").write_text("{}")
            with self.assertRaisesRegex(AssertionError, "rescued study"):
                check.check_fit_failure(root, "f" * 64, rows)


if __name__ == "__main__":
    unittest.main()
