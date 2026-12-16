"""One-command demo on simulated judge scores (labelled as such).

A simulated LLM judge emits a confidence score for each answer; the
answer is correct with probability equal to that score, so the score is
calibrated by construction. Nothing here is a real model or a real
benchmark: it shows the mechanics and that empirical coverage tracks
the chosen alpha on held-out simulated data.
"""

from __future__ import annotations

import json
import random

from .core import calibrate


def simulated_judge_records(n, seed, a=8.0, b=2.0):
    rng = random.Random(seed)
    records = []
    for _ in range(n):
        score = rng.betavariate(a, b)
        records.append({"score": round(score, 6), "correct": rng.random() < score})
    return records


def main(as_json=False, *, alpha=0.1, seed=7, n=400):
    if not 0.0 < alpha < 1.0:
        raise ValueError(f"--alpha must be in (0, 1), got {alpha!r}")
    if n < 1:
        raise ValueError("--n must be at least 1")
    calibration = simulated_judge_records(n, seed=seed)
    held_out = simulated_judge_records(n, seed=seed + 1)
    gate = calibrate(calibration, alpha=alpha)
    stats = gate.evaluate(held_out)

    if as_json:
        print(json.dumps({
            "simulated": True,
            "alpha": alpha,
            "n": stats["n"],
            "coverage": stats["coverage"],
            "emit_rate": stats["emit_rate"],
            "selective_error": stats["selective_error"],
            "marginal_emitted_error": stats["marginal_emitted_error"],
        }, sort_keys=True))
        return 0

    print("conformal-gate demo [simulated judge scores, no real model]")
    print(f"calibration n={gate.n_calibration}  alpha={alpha}  qhat={gate.qhat:.3f}  tau={gate.tau:.3f}")
    print("rule: emit only if the prediction set is exactly {correct}; abstain otherwise")
    for score in (0.97, 0.72, 0.41):
        d = gate.decide_record({"score": score})
        print(f"  score={score:.2f} -> {d['decision']:7s} set={d['prediction_set']}")
    error = stats["selective_error"]
    selective = "n/a" if error is None else f"{error:.3f}"
    print(
        f"held-out simulated n={stats['n']}: coverage={stats['coverage']:.3f} "
        f"(target >= {1 - alpha:.2f}), emit_rate={stats['emit_rate']:.3f}, "
        f"selective_error={selective}, "
        f"marginal_emitted_error={stats['marginal_emitted_error']:.3f} (bound: alpha={alpha})"
    )
    shifted = simulated_judge_records(200, seed=9, a=2.0, b=5.0)
    shift = gate.check_shift(shifted)
    print(
        f"shift check on a degraded simulated judge: warning={shift['warning']} "
        f"(KS~{shift['ks_statistic_approx']:.3f}, mean {shift['calibration_top_prob_mean']:.3f} "
        f"-> {shift['live_top_prob_mean']:.3f}) -- recalibrate before trusting the gate"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
