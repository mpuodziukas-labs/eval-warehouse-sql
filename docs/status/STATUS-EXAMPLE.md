# Status example: eval-warehouse-sql

Measured 2026-12-17 on the branch `work/20261215-analyst`. Every number below comes from the command beside it.

## Situation

SQLite queries over a seeded warehouse of LLM eval results. Nine queries: five on version regression, worst
categories, p95 latency, flaky cases and weekly trend, and four analyst checks (Simpson reversal, sample
ratio mismatch, join fan-out, uncorrected judge). Standard library only, no network.

| check | command | result |
|---|---|---|
| unit tests | `make test` | 57 passed |
| planted-fault mutants | `make mutants` | mutants killed 24/24 |
| gate on seeded data | `python3 evaluate.py --gate` | exit 1, `gate: FAIL, 2 REGRESSION, 0 DRIFT, 0 INCONCLUSIVE rows` |
| rows loaded | `python3 evaluate.py` | 3456 synthetic rows, seed 42 |

## SWOT

| | |
|---|---|
| Strengths | Every query has an exact expected result on a 14-row hand-built fixture. Each planted case has a control that stays quiet. Mutants show the suite goes red when a query is broken. |
| Weaknesses | The thresholds (5 points, 2 standard errors) are fixed in the query. The rule reads the overall pass rate, so item mix can hide a category drop. |
| Opportunities | Read the per-category rates in the regression rule. Add a clustered standard error. Add a second SQL engine to test the p95 query against `PERCENTILE_CONT`. |
| Threats | Readers may take seeded numbers for real model behaviour. A generator change shifts every README number until `make regen` is run. |

## Next 3 steps

1. Add a per-category column to the regression query and a planted case for it, closing the `make false-pass` gap.
2. Run the suite against a second engine to check the nearest-rank p95 query.
3. Add a clustered standard error for the sample-ratio check.

## Decision

Decision: keep the two-part rule (drop of 0.05 and 2 standard errors) rather than size alone. Record:
[docs/decisions/0005-regression-needs-size-and-significance.md](../decisions/0005-regression-needs-size-and-significance.md).

| order | effect |
|---|---|
| First | Small, noisy drops read `INCONCLUSIVE` and exit 3, so CI does not fail on them. |
| Second | A real but small regression below 0.05 is not flagged at all, so the size floor trades missed small drops for fewer false alarms. |
| Third | Readers learn to read exit 3 as "look at it", which only holds if someone looks; an ignored exit 3 becomes the same as a pass. |
