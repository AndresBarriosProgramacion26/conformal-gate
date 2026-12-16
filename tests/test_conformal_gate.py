import json
import math
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from conformal_gate import Gate, calibrate, conformal_quantile, sweep_alphas  # noqa: E402
from conformal_gate.cli import main as cli_main  # noqa: E402
from conformal_gate.demo import simulated_judge_records  # noqa: E402


def score_records(pairs):
    return [{"score": s, "correct": c} for s, c in pairs]


class QuantileTests(unittest.TestCase):
    def test_finite_sample_corrected_rank(self):
        # n=9, alpha=0.1 -> rank ceil(10*0.9)=9 -> max score
        self.assertEqual(conformal_quantile([i / 10 for i in range(9)], 0.1), 0.8)

    def test_rank_rounds_up(self):
        # n=19, alpha=0.1 -> rank ceil(20*0.9)=18 -> 18th smallest
        scores = [i / 100 for i in range(19)]
        self.assertEqual(conformal_quantile(scores, 0.1), 0.17)

    def test_too_small_calibration_is_infinite(self):
        self.assertTrue(math.isinf(conformal_quantile([0.1, 0.2], 0.1)))

    def test_alpha_validation(self):
        for bad in (0.0, 1.0, -0.1, 1.5):
            with self.assertRaises(ValueError):
                conformal_quantile([0.5], bad)

    def test_empty_calibration_rejected(self):
        with self.assertRaises(ValueError):
            calibrate([])


class ScoreModeTests(unittest.TestCase):
    def setUp(self):
        # Confident and mostly right: qhat lands well below 0.5.
        self.gate = calibrate(simulated_judge_records(400, seed=7), alpha=0.1)

    def test_high_score_emits(self):
        d = self.gate.decide_record({"score": 0.99})
        self.assertEqual(d["decision"], "emit")
        self.assertEqual(d["prediction_set"], ["correct"])

    def test_low_score_abstains(self):
        d = self.gate.decide_record({"score": 0.5})
        self.assertEqual(d["decision"], "abstain")

    def test_confidently_wrong_abstains_with_reason(self):
        gate = calibrate(score_records([(0.99, True)] * 99 + [(0.99, False)]), alpha=0.5)
        d = gate.decide_record({"score": 0.01})
        self.assertEqual(d["decision"], "abstain")
        self.assertEqual(d["prediction_set"], ["incorrect"])
        self.assertIn("confidently wrong", d["reason"])

    def test_held_out_coverage_tracks_alpha(self):
        stats = self.gate.evaluate(simulated_judge_records(2000, seed=123))
        self.assertGreaterEqual(stats["coverage"], 0.87)  # target 0.90, seeded sim
        self.assertLessEqual(stats["marginal_emitted_error"], 0.13)
        self.assertGreater(stats["emit_rate"], 0.3)

    def test_smaller_alpha_abstains_more(self):
        strict = calibrate(simulated_judge_records(400, seed=7), alpha=0.02)
        held = simulated_judge_records(400, seed=8)
        self.assertLess(strict.evaluate(held)["emit_rate"], self.gate.evaluate(held)["emit_rate"])

    def test_tiny_calibration_always_abstains_and_warns(self):
        gate = calibrate(score_records([(0.99, True), (0.98, True)]), alpha=0.1)
        self.assertTrue(math.isinf(gate.qhat))
        self.assertTrue(gate.warnings)
        self.assertEqual(gate.decide_record({"score": 0.999})["decision"], "abstain")


class ProbsModeTests(unittest.TestCase):
    def setUp(self):
        records = []
        for i in range(200):
            label = "A" if i % 10 else "B"  # 90% A at p=0.9: calibrated-ish
            records.append({"probs": {"A": 0.9, "B": 0.1}, "label": label})
        self.gate = calibrate(records, alpha=0.1)

    def test_singleton_emits_label(self):
        d = self.gate.decide_record({"probs": {"A": 0.95, "B": 0.05}})
        self.assertEqual((d["decision"], d["emitted_label"]), ("emit", "A"))

    def test_ambiguous_abstains(self):
        d = self.gate.decide_record({"probs": {"A": 0.55, "B": 0.45}})
        self.assertEqual(d["decision"], "abstain")
        self.assertEqual(sorted(d["prediction_set"]), ["A", "B"])

    def test_unnormalised_probs_are_normalised(self):
        d = self.gate.decide_record({"probs": {"A": 19.0, "B": 1.0}})
        self.assertEqual(d["decision"], "emit")

    def test_evaluate_metrics_hand_checked(self):
        records = [
            {"probs": {"A": 0.95, "B": 0.05}, "label": "A"},  # emit, right, covered
            {"probs": {"A": 0.95, "B": 0.05}, "label": "B"},  # emit, wrong, not covered
            {"probs": {"A": 0.55, "B": 0.45}, "label": "B"},  # abstain, covered
            {"probs": {"A": 0.55, "B": 0.45}, "label": "A"},  # abstain, covered
        ]
        stats = self.gate.evaluate(records)
        self.assertEqual(stats["coverage"], 0.75)
        self.assertEqual(stats["emit_rate"], 0.5)
        self.assertEqual(stats["selective_error"], 0.5)
        self.assertEqual(stats["marginal_emitted_error"], 0.25)


class ValidationTests(unittest.TestCase):
    def test_mixed_modes_rejected(self):
        with self.assertRaises(ValueError):
            calibrate([{"score": 0.9, "correct": True}, {"probs": {"A": 1.0}, "label": "A"}])

    def test_mode_mismatch_at_decide_rejected(self):
        gate = calibrate(simulated_judge_records(50, seed=1), alpha=0.1)
        with self.assertRaises(ValueError):
            gate.decide_record({"probs": {"A": 0.9, "B": 0.1}})

    def test_bad_score_rejected(self):
        for bad in (-0.1, 1.1, "high", True):
            with self.assertRaises(ValueError):
                calibrate([{"score": bad, "correct": True}])

    def test_missing_label_rejected(self):
        with self.assertRaises(ValueError):
            calibrate([{"score": 0.9}])
        with self.assertRaises(ValueError):
            calibrate([{"probs": {"A": 0.9, "B": 0.1}}])

    def test_unknown_label_rejected(self):
        with self.assertRaises(ValueError):
            calibrate([{"probs": {"A": 0.9, "B": 0.1}, "label": "C"}])


class ShiftTests(unittest.TestCase):
    def setUp(self):
        self.gate = calibrate(simulated_judge_records(400, seed=7), alpha=0.1)

    def test_same_distribution_no_warning(self):
        result = self.gate.check_shift(simulated_judge_records(300, seed=42))
        self.assertFalse(result["warning"])

    def test_degraded_scores_warn(self):
        result = self.gate.check_shift(simulated_judge_records(300, seed=42, a=2.0, b=5.0))
        self.assertTrue(result["warning"])


class PersistenceAndCliTests(unittest.TestCase):
    def test_gate_json_round_trip(self):
        gate = calibrate(simulated_judge_records(100, seed=3), alpha=0.1)
        clone = Gate.from_dict(json.loads(json.dumps(gate.to_dict())))
        self.assertEqual(clone.qhat, gate.qhat)
        self.assertEqual(clone.decide_record({"score": 0.99}), gate.decide_record({"score": 0.99}))

    def test_infinite_qhat_round_trip(self):
        gate = calibrate(score_records([(0.99, True)]), alpha=0.1)
        clone = Gate.from_dict(json.loads(json.dumps(gate.to_dict())))
        self.assertTrue(math.isinf(clone.qhat))

    def test_cli_calibrate_decide_evaluate_shift_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            cal = os.path.join(tmp, "cal.jsonl")
            gate_path = os.path.join(tmp, "gate.json")
            with open(cal, "w") as fh:
                for r in simulated_judge_records(200, seed=5):
                    fh.write(json.dumps(r) + "\n")
            self.assertEqual(cli_main(["calibrate", cal, "--alpha", "0.1", "--out", gate_path]), 0)
            self.assertEqual(cli_main(["decide", "--gate", gate_path, "--score", "0.99"]), 0)
            self.assertEqual(cli_main(["decide", "--gate", gate_path, "--score", "0.5"]), 2)
            self.assertEqual(cli_main(["evaluate", "--gate", gate_path, "--input", cal]), 0)
            self.assertEqual(
                cli_main(["evaluate", "--gate", gate_path, "--input", cal, "--min-coverage", "0.999"]), 2
            )
            self.assertEqual(cli_main(["check-shift", "--gate", gate_path, "--input", cal]), 0)
            self.assertEqual(cli_main(["decide", "--gate", gate_path, "--score", "2.0"]), 1)

    def test_demo_runs_clean(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        proc = subprocess.run(
            [sys.executable, "-m", "conformal_gate.demo"],
            cwd=root, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("simulated", proc.stdout)
        self.assertIn("coverage=", proc.stdout)


class SweepTests(unittest.TestCase):
    def setUp(self):
        self.cal = simulated_judge_records(400, seed=11)
        self.held = simulated_judge_records(400, seed=12)

    def test_rows_sorted_deduped_and_held_out(self):
        rows = sweep_alphas(self.cal, self.held, alphas=[0.2, 0.05, 0.2, 0.1])
        self.assertEqual([r["alpha"] for r in rows], [0.05, 0.1, 0.2])
        self.assertTrue(all(r["in_sample"] is False for r in rows))

    def test_coverage_non_increasing_as_alpha_grows(self):
        rows = sweep_alphas(self.cal, self.held)
        coverages = [r["coverage"] for r in rows]
        self.assertEqual(coverages, sorted(coverages, reverse=True))
        # marginal emitted error stays in alpha's neighbourhood on held-out data
        for r in rows:
            self.assertLessEqual(r["marginal_emitted_error"], r["alpha"] + 0.05)

    def test_in_sample_flagged_when_no_held_out(self):
        rows = sweep_alphas(self.cal, alphas=[0.1])
        self.assertTrue(rows[0]["in_sample"])

    def test_too_small_calibration_row_always_abstains(self):
        rows = sweep_alphas(score_records([(0.9, True)] * 5), self.held, alphas=[0.01])
        self.assertTrue(rows[0]["always_abstains"])
        self.assertIsNone(rows[0]["tau"])
        self.assertEqual(rows[0]["emit_rate"], 0.0)

    def test_empty_alphas_rejected(self):
        with self.assertRaises(ValueError):
            sweep_alphas(self.cal, self.held, alphas=[])

    def test_cli_sweep_exit_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            cal = os.path.join(tmp, "cal.jsonl")
            held = os.path.join(tmp, "held.jsonl")
            for path, records in ((cal, self.cal), (held, self.held)):
                with open(path, "w", encoding="utf-8") as fh:
                    for record in records:
                        fh.write(json.dumps(record) + "\n")
            self.assertEqual(
                cli_main(["sweep", "--calibration", cal, "--input", held, "--alphas", "0.05,0.1"]), 0
            )
            self.assertEqual(cli_main(["sweep", "--calibration", cal, "--json"]), 0)


if __name__ == "__main__":
    unittest.main()
