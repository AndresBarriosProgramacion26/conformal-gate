# Changelog

All notable changes to conformal-gate. Format follows Keep a Changelog;
versions follow semver over the public API in `conformal_gate/__init__.py`.

## [0.1.0] - 2026-12-15

### Added
- LAC split-conformal emit/abstain gate (`conformal_gate.core`):
  finite-sample-corrected quantile threshold at a chosen alpha,
  prediction sets, emit only on a singleton (score mode: `{correct}`),
  abstain reasons for empty/ambiguous/confidently-wrong sets.
- Two calibration modes: judge score + correctness, and per-label
  probabilities + label. Modes cannot be mixed.
- `evaluate`: empirical coverage, emit/abstain rate, selective error,
  marginal emitted error, mean prediction-set size.
- `check_shift`: heuristic drift warning (approximate KS + mean shift
  of top-label probabilities vs calibration). A warning means
  recalibrate; no warning is not proof of exchangeability.
- CLI (`conformal-gate`): `demo`, `calibrate`, `decide`,
  `evaluate` (with CI thresholds), `check-shift`. Exit 0 emit/pass,
  2 abstain/fail, 1 input error.
- Simulated-judge demo (`python -m conformal_gate.demo`), labelled
  simulated, plus a simulated example calibration/held-out pair.
- 26 deterministic unit tests; CI on Python 3.10-3.13 plus demo smoke.
  Stdlib only, no runtime dependencies.
