# 0005: a drop is a regression only when it is large and clears two standard errors

Status: accepted (2026-12-17)

## Context

`queries/01_pass_rate_regression.sql` compares each prompt version with the previous version and with the best
earlier version of the same model. Each version has a few hundred runs, so a drop of five points can be noise.
The gate in `evaluate.py` turns the flag column into an exit code that CI reads.

## Decision

A row needs both a drop of at least 0.05 and a drop of at least 2.0 times `diff_se` (the unpooled standard error
of the difference, `analyst.diff_se`). A drop that clears the size but not the multiple reads `INCONCLUSIVE`.
Against the previous version the flag is `REGRESSION`; against the best earlier version it is `DRIFT`.
`evaluate.py --gate` exits 1 for any `REGRESSION` or `DRIFT`, 3 when the only flags are `INCONCLUSIVE`, 2 when
there are no rows, and 0 otherwise. Both constants are written in the query, not read from a setting.

## Alternatives considered

- Threshold on size only: simple, but a small version with a noisy rate would fail the build at random.
  Lost because a gate that cries wolf gets switched off.
- Significance only: with enough runs a one-point change clears two standard errors and blocks a release over
  a gap nobody cares about. Lost; the size floor keeps the gate to changes a reader would act on.
- Treat `INCONCLUSIVE` as a pass (exit 0): hides a possible regression. Treat it as a failure (exit 1): makes
  it indistinguishable from a confirmed one. Lost; a separate exit code 3 lets the caller choose.
- Configurable thresholds: more flexible, but a threshold that can be changed per run can be tuned until the
  gate passes. Lost; the constants live in the reviewed query.

## Consequences

- The five-point and two-standard-error values are a convention, not a derived optimum. Changing them means
  editing the query and the planted cases in the tests.
- The rule reads the overall pass rate, so a change in item mix can hide a category drop or fake a regression
  (`make false-pass`, `make false-fail`).
- A caller that treats any nonzero exit as failure will also fail on exit 3; CI here requires exit 1 on the
  seeded data.
