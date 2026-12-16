# Changelog

All notable changes to conformal-gate. Format follows Keep a Changelog;
versions follow semver over the public API in `conformal_gate/__init__.py`.

## [0.11.0] - 2026-12-16

### Added
- `demo --json` prints the simulated demo metrics as one JSON object
  (`simulated: true`, alpha, held-out n, coverage, emit rate,
  selective error, marginal emitted error) for scripts; the default
  text demo is unchanged. Contributed in #15 (piyushh62), closing #14.
- 2 more tests (62 total): JSON validity and metric parity with the
  seeded evaluation, default text output unchanged.

## [0.10.0] - 2026-12-16

### Added
- Top-level `--version` flag prints `conformal-gate <version>` and
  exits 0 without a subcommand or gate file. Contributed in #13
  (AndresBarriosProgramacion26), closing #12.
- 1 more test (60 total): exact version output, zero exit, empty
  stderr via subprocess.

## [0.9.0] - 2026-12-16

### Fixed
- `evaluate --max-selective-error` no longer silently passes when no
  records emit: selective error is undefined at zero emits, so the
  gate now fails with exit 2 naming the emit count. Without the flag,
  behaviour is unchanged. Contributed in #11
  (HarshavardhanreddyR), closing #10.
- 4 more tests (59 total): all-abstain gate failure, all-abstain
  without the flag, defined-error thresholds, combined failures.

## [0.8.0] - 2026-12-16

### Added
- Batch `decide --input` prints a one-line summary on stderr after
  the decisions (`decide: N records, E emit, A abstain`). Stdout
  stays pure JSONL for pipes; exit codes unchanged, and the error
  path prints no summary. Summary counts asserted in the existing
  batch tests (55 total); README test count corrected 53 -> 55.

## [0.7.0] - 2026-12-16

### Added
- `evaluate --min-per-label-coverage X`: CI gate on per-label
  coverage, exit 2 naming every label below X with its n (small-n
  labels are visibly small-n, not silently exempt). Marginal
  `--min-coverage` could pass while a label sat at 0%; this is the
  gate that catches it. `evaluate` now reports every failed gate in
  one run instead of stopping at the first.
- 2 new tests (55 total): fail naming the under-covered label while
  marginal coverage passes, pass under a class-conditional gate, and
  no-flag behaviour unchanged.

## [0.6.0] - 2026-12-15

### Added
- Mondrian (class-conditional) calibration, opt-in for probs mode:
  `calibrate(..., class_conditional=True)` / `calibrate
  --class-conditional` (also on `sweep`). Each label gets its own
  quantile from records whose true label it is, so coverage holds per
  label instead of only marginally. Labels with too few calibration
  records for `alpha` (or never true in calibration) get an infinite
  threshold — never ruled out, always abstain — with a named warning;
  per-label counts under 100 warn as coarse. `evaluate` reports
  `per_label` coverage/emit/selective error for every gate, Mondrian
  or not, so an under-covered label is visible either way.
  Class-conditional gates save as format `conformal-gate/2`;
  `conformal-gate/1` gates still load.
- 7 new tests (53 total): marginal gate hiding a 0%-coverage label,
  class-conditional fixing it, too-small/never-true label abstention,
  score-mode rejection, /2 round-trip + /1 compatibility, CLI flag.

## [0.5.0] - 2026-12-15

### Added
- Stdin records: `--input -` (and `load_records("-")`) reads records
  from stdin, sniffing JSONL / JSON array / CSV from the content, so a
  judge export can pipe straight into any command. Empty stdin is an
  input error (exit 1), never a silent empty batch.
- 3 new tests (46 total): stdin JSONL batch, stdin CSV sniffing,
  stdin JSON array + empty-stdin error.

## [0.4.0] - 2026-12-15

### Added
- Batch decide: `conformal-gate decide --gate gate.json --input
  records.jsonl` (JSONL/JSON/CSV via `load_records`) prints one JSON
  decision per line, exit 0 if every record emits, 2 if any abstains,
  1 on input error with nothing partial on stdout (all records are
  decided before any output). Single-record `--score`/`--probs` mode
  unchanged.
- 5 new tests (43 total): batch all-emit / any-abstain exit codes, CSV
  batch input, no partial stdout on error, empty input.

## [0.3.0] - 2026-12-15

### Added
- CSV record input (`load_records` and therefore every CLI command):
  header row required; score mode `score,correct` (`correct` accepts
  true/false/1/0, case-insensitive; empty = unlabelled), probs mode
  `label` plus one `p_<label>` column per label. Extra columns are
  ignored; malformed rows raise with the line number, never silently
  skipped. Stdlib `csv` only.
- 6 new tests (38 total): both CSV modes, unlabelled rows, malformed
  rows/headers with line numbers, BOM, CLI calibrate from CSV.

## [0.2.0] - 2026-12-15

### Added
- Alpha sweep (`sweep_alphas` + `conformal-gate sweep`): risk/coverage
  curve over alpha (coverage, emit/abstain rate, selective and marginal
  emitted error, mean set size) evaluated on held-out records, for
  choosing alpha before shipping. Without held-out records the rows are
  flagged in-sample. Table output by default, `--json` for machines.
- 6 new tests (32 total): sweep ordering/dedup, coverage monotonicity
  in alpha, in-sample flagging, too-small-calibration row, CLI exit codes.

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
