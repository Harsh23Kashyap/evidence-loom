import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import metrics, model, text


class TextTests(unittest.TestCase):
    def test_exact_unicode_offsets_and_decimal(self):
        response = "  A😀 has 3.14 units.\nCafé stays open!  Yes?\n "
        parsed = text.units(response)
        self.assertEqual(
            [u.text for u in parsed],
            ["A😀 has 3.14 units.", "Café stays open!", "Yes?"],
        )
        self.assertTrue(all(response[u.start : u.end] == u.text for u in parsed))
        self.assertEqual(parsed[0].start, 2)
        self.assertEqual(text.units(" \n\r "), [])

    def test_source_markers_are_not_annotations(self):
        self.assertEqual(
            text.passages("passage 1:a\n\nPassage 2:b\npassage 3:c\n"), ["a", "b", "c"]
        )
        for bad in [
            "passage 1:a\npassage 3:c",
            "instruction\npassage 1:a\npassage 2:b\npassage 3:c",
        ]:
            with self.assertRaises(ValueError):
                text.passages(bad)

    def test_features_use_context_and_other_generators(self):
        answers = [(m, "Moon fish cost 9.") for m in text.MODELS]
        rows = text.feature_group(["Moon fish cost 9."] * 3, answers)
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["evidence"][:4], [0, 0, 0, 0])
        self.assertEqual(rows[0]["variation"], [0, 0, 0])
        unsupported = text.feature_group(["Sun birds cost 2."] * 3, answers)
        self.assertGreater(unsupported[0]["evidence"][0], 0)
        self.assertEqual(unsupported[0]["variation"][:2], [0, 0])
        self.assertGreater(unsupported[0]["variation"][2], 0)
        self.assertEqual(sum(rows[3]["model"]), 1)
        changed = answers.copy()
        changed[0] = (changed[0][0], "Purple rivers cost 40.")
        self.assertGreater(
            text.feature_group(["Moon fish cost 9."] * 3, changed)[0]["variation"][0], 0
        )
        with self.assertRaises(ValueError):
            text.feature_group(["x"] * 3, answers[:-1])

    def test_empty_content_and_numbers(self):
        rows = text.feature_group(["x"] * 3, [(m, "The and of.") for m in text.MODELS])
        self.assertEqual(rows[0]["evidence"][0:2], [0, 0])
        self.assertEqual(text.numbers("1,000 30% 3.14"), {"1000", "30%", "3.14"})
        self.assertEqual(text.jaccard(set(), set()), 0)
        self.assertEqual(text.cosine(set(), {"x"}), 0)


class MetricTests(unittest.TestCase):
    def test_unions_do_not_double_count(self):
        self.assertEqual(
            metrics.merge([[2, 4], [1, 3], [7, 8], [4, 5]]), [[1, 5], [7, 8]]
        )
        self.assertEqual(
            metrics.intersect_length([[1, 5], [7, 8]], [[2, 4], [3, 8]]), 4
        )
        with self.assertRaises(ValueError):
            metrics.merge([[1, 1]])

    def test_gold_text_and_implicit_truth(self):
        labels = [
            {"start": 1, "end": 3, "text": "bc", "implicit_true": True},
            {"start": 2, "end": 4, "text": "cd"},
        ]
        self.assertEqual(metrics.gold_intervals("abcdef", labels), [[1, 4]])
        self.assertEqual(metrics.gold_intervals("abcdef", labels, True), [[2, 4]])
        with self.assertRaises(ValueError):
            metrics.gold_intervals("abcdef", [{"start": 1, "end": 3, "text": "wrong"}])

    def test_exact_budget_and_ties(self):
        self.assertEqual([metrics.budget(i) for i in [0, 1, 5, 6]], [0, 1, 1, 2])
        rows = [
            {"response_id": "2", "start": 0},
            {"response_id": "10", "start": 4},
            {"response_id": "10", "start": 0},
        ]
        self.assertEqual(metrics.rank(rows, [1, 1, 1]), [2, 1, 0])
        with self.assertRaises(ValueError):
            metrics.rank(rows, [1, math.nan, 0])
        self.assertIsNone(metrics.recall(0, 0))

    def test_negative_target_is_preserved(self):
        self.assertEqual(metrics.assess(0.049, 0.01, 0.08), "missed")
        self.assertEqual(metrics.assess(0.06, 0, 0.1), "missed")
        self.assertEqual(metrics.assess(0.05, 0.001, 0.1), "met")
        self.assertEqual(metrics.assess(math.nan, 0.01, 0.1), "inconclusive")


class ModelTests(unittest.TestCase):
    def test_fit_stationarity_constant_feature_and_prediction(self):
        x = np.array([[-2, 4], [-1, 4], [1, 4], [2, 4]], float)
        fitted = model.fit(x, [0, 0, 1, 1], 0.1)
        self.assertLessEqual(fitted["gradient_inf"], 1e-8)
        self.assertEqual(fitted["scale"][1], 1)
        self.assertGreater(
            model.predict(fitted, [[2, 4]])[0], model.predict(fitted, [[-2, 4]])[0]
        )
        self.assertEqual(fitted["n_fit_units"], 4)
        self.assertTrue(np.isfinite(model.predict(fitted, [[1e6, 4]])).all())

    def test_fractional_constant_is_not_amplified_by_reduction_roundoff(self):
        x = [[float(i % 2), 1 / 3] for i in range(1000)]
        fitted = model.fit(x, [i % 2 for i in range(1000)], 0.1)
        self.assertEqual(fitted["mean"][1], 1 / 3)
        self.assertEqual(fitted["scale"][1], 1)
        self.assertEqual(fitted["weights"][2], 0)

    def test_rejects_single_class_and_nonfinite_fit(self):
        with self.assertRaises(ValueError):
            model.fit([[1], [2]], [0, 0], 0.1)
        with self.assertRaises(ValueError):
            model.fit([[math.nan], [2]], [0, 1], 0.1)

    def test_gradient_matches_finite_difference(self):
        design = np.array([[1.0, -1], [1.0, 0], [1.0, 2]])
        target = np.array([0.0, 1.0, 1.0])
        beta = np.array([0.2, -0.3])
        step = 1e-5
        value, gradient, hessian = model.objective_gradient_hessian(
            beta, design, target, 0.1
        )
        self.assertTrue(np.isfinite(value))
        for j in range(2):
            offset = np.zeros(2)
            offset[j] = step
            plus = model.objective_gradient_hessian(beta + offset, design, target, 0.1)
            minus = model.objective_gradient_hessian(beta - offset, design, target, 0.1)
            self.assertAlmostEqual(
                gradient[j], (plus[0] - minus[0]) / (2 * step), places=8
            )
            np.testing.assert_allclose(
                hessian[:, j], (plus[1] - minus[1]) / (2 * step), atol=1e-9
            )


class QueueTests(unittest.TestCase):
    def test_answer_schedule_ranks_answers_then_keeps_source_order(self):
        from src.queue import order, counts

        rows = [
            {
                "source_id": "s",
                "response_id": rid,
                "start": start,
                "end": start + 3,
                "gold_chars": int(start == 0),
                "gold_without_implicit_chars": 0,
            }
            for rid, start in [("a", 4), ("b", 5), ("a", 0), ("b", 1)]
        ]
        ordering = order(rows, "answer", [0.9, 0.5, 0.1, 0.8])
        self.assertEqual(ordering, [2, 0, 3, 1])
        record = counts(
            rows,
            ordering,
            {"gold_total": 1, "without_implicit_total": 0, "all_chars": 20},
        )
        self.assertEqual(record["review_units"], 1)
        self.assertEqual(record["selected_units"], [2])
        self.assertEqual(record["gold_captured"], 1)
        with self.assertRaises(ValueError):
            counts(rows, [0, 0, 1, 2], {"gold_total": 1})


class BootstrapTests(unittest.TestCase):
    def test_undefined_draw_retains_other_positions_and_forces_inconclusive(self):
        import json
        import tempfile
        from unittest.mock import patch
        from src.study import bootstrap

        ids = [str(i) for i in range(150)]
        proposed = [
            {
                "source_id": sid,
                "gold_total": 0 if i == 0 else 10,
                "gold_captured": 0 if i == 0 else 2,
            }
            for i, sid in enumerate(ids)
        ]
        control = [
            {
                "source_id": sid,
                "gold_total": 0 if i == 0 else 10,
                "gold_captured": 0 if i == 0 else 1,
            }
            for i, sid in enumerate(ids)
        ]
        plan = {
            "seed": 20261128,
            "generator": "numpy.PCG64",
            "test_source_ids": ids,
            "indices": [[0] * 150] + [[1] * 150 for _ in range(5999)],
        }
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "results").mkdir()
            (root / "results/bootstrap-plan.json").write_text(json.dumps(plan))
            with patch("src.study.ROOT", root):
                result = bootstrap(
                    {
                        "extension": {"sources": proposed},
                        "evidence": {"sources": control},
                    },
                    "evidence",
                )
        self.assertEqual(result["status"], "inconclusive")
        self.assertIsNone(result["ci95"])
        self.assertEqual(result["undefined_indices"], [0])
        self.assertEqual(len(result["draws"]), 6000)
        self.assertIsNone(result["draws"][0])
        self.assertEqual(result["draws"][1:], [0.1] * 5999)


class ValidationGateTests(unittest.TestCase):
    def test_heldout_requires_exact_passed_raw_development_report(self):
        from copy import deepcopy
        from src.study import validate_development_report

        lock = {
            "freeze_sha256": "frozen",
            "files": [{"path": "results/models.json", "sha256": "actual"}],
        }
        report = {
            "passed": True,
            "phase": "development",
            "freeze_sha256": "frozen",
            "artifacts": {"results/models.json": "actual"},
            "raw_source_parity": {"status": "passed"},
        }
        validate_development_report(report, lock)
        for key, value in [
            ("passed", 1),
            ("passed", False),
            ("phase", "test"),
            ("freeze_sha256", "other"),
            ("artifacts", {}),
            ("raw_source_parity", {"status": "skipped"}),
        ]:
            bad = deepcopy(report)
            bad[key] = value
            with self.assertRaises(ValueError):
                validate_development_report(bad, lock)


class QuantizedRankingTests(unittest.TestCase):
    def test_exact_binary_half_even_and_near_ties(self):
        self.assertEqual(metrics.rank_key(1 / 2048), 0.0004882812)
        self.assertEqual(metrics.rank_key(3 / 2048), 0.0014648438)
        rows = [{"response_id": "a", "start": 0}, {"response_id": "b", "start": 0}]
        self.assertEqual(metrics.rank(rows, [0.5 - 1e-12, 0.5 + 1e-12]), [0, 1])
        self.assertEqual(metrics.rank(rows, [0.5, 0.5 + 6e-11]), [1, 0])

    def test_answer_max_and_auc_share_quantization_without_changing_budget(self):
        from src.queue import order, counts
        from src.descriptive import auc

        rows = [
            {
                "response_id": rid,
                "start": i * 2,
                "end": i * 2 + 1,
                "gold_chars": 1,
                "gold_without_implicit_chars": 0,
            }
            for i, rid in enumerate(["a", "a", "b", "b"])
        ]
        values = [0.4, 0.5 - 1e-12, 0.5 + 1e-12, 0.3]
        selected = order(rows, "answer", values)
        self.assertEqual(selected, [0, 1, 2, 3])
        for key in ["answer", "evidence"]:
            record = counts(
                rows,
                order(rows, key, values),
                {"gold_total": 4, "without_implicit_total": 0, "all_chars": 8},
            )
            self.assertEqual(record["review_units"], 1)
        self.assertEqual(auc([0, 1], [0.5 - 1e-12, 0.5 + 1e-12]), 0.5)
        self.assertEqual(auc([0, 1], [0.5, 0.5 + 6e-11]), 1)


if __name__ == "__main__":
    unittest.main()
