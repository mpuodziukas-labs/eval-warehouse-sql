# SPEC: eval-warehouse-sql

Five SQL queries (window functions and CTEs) over a synthetic LLM eval-results table in SQLite, a seeded generator, and an offline check that the output matches the README.

## Problem
A team running evals needs to see which model or prompt version regressed, which categories fail most, where latency is worst, which cases are flaky and how the pass rate moves by week. This repo shows those five queries working on a small synthetic dataset, with a planted regression so there is something to find.

## Non-goals
- Not a measurement of any real model, prompt or client. All 3456 rows come from a seeded random generator.
- Not a scale test: about 3,500 rows in memory.
- No significance test on the regression threshold.

## Requirements
Each requirement names the command whose output decides it. A test covers a requirement with the tag `covers: R<n>` in a comment. Test counts are for the full suite of 19 tests.

- **R1** `evaluate.py` loads the synthetic rows, prints one section per query, is deterministic, and exits 0. Oracle: `python3 evaluate.py` first line is `loaded 3456 synthetic eval rows (seed 42)`; `python3 -m pytest -q -k "report_ or evaluate_command"` ends with `3 passed, 16 deselected`.
- **R2** The five queries exist in the order `pass_rate_regression`, `worst_categories`, `latency_p95`, `flaky_cases`, `weekly_trend`, each with a `-- question:` line. Oracle: `python3 -m pytest -q -k all_queries_present` ends with `1 passed, 18 deselected`.
- **R3** Each query returns its exact expected rows on a 14-row hand-built fixture. Oracle: `python3 -m pytest -q -k "test_pass_rate_regression or test_worst_categories or test_latency_p95 or test_flaky_cases or test_weekly_trend"` ends with `5 passed, 14 deselected`.
- **R4** On the synthetic data, `pass_rate_regression` flags exactly two rows as REGRESSION: alpha-7b v3 (delta -0.089) and beta-13b v3 (delta -0.284). The generator plants a version effect for beta-13b v3; the alpha-7b v3 drop follows a planted gain at v2. Oracle: `python3 evaluate.py` prints `| alpha-7b  | v3             | 384  | 0.596     | 0.685          | -0.089 | REGRESSION |` and `| beta-13b  | v3             | 384  | 0.430     | 0.714          | -0.284 | REGRESSION |`; `python3 -m pytest -q -k planted_regressions` ends with `1 passed, 18 deselected`.
- **R5** The schema rejects a duplicate natural key and a `passed` value outside 0 and 1, and creates three indexes. Oracle: `python3 -m pytest -q -k "schema_rejects or indexes_exist"` ends with `2 passed, 17 deselected`.
- **R6** A query edited so it never flags a regression gives a different result from the real one, so the regression test is not insensitive to the flag. Oracle: `python3 -m pytest -q -k mutant_regression_flag` ends with `1 passed, 18 deselected`.
- **R7** The generator is seeded: the same seed gives the same rows, a different seed gives different rows, and the default seed gives exactly 3456 rows that all load. Oracle: `python3 -m pytest -q -k "seeded_and_sized or exactly_3456"` ends with `2 passed, 17 deselected`.
- **R8** The output block in README.md equals the current `evaluate.py` output. Oracle: `python3 -m pytest -q -k readme_contains_exact_output` ends with `1 passed, 18 deselected`.
- **R9** `warehouse.py` and `evaluate.py` import only the standard library and each other. Oracle: `python3 -m pytest -q -k standard_library` ends with `1 passed, 18 deselected`.
- **R10** Every requirement in this file is covered by a tagged test and every tag names a requirement; the test command fails otherwise. Oracle: `python3 tools/spec_trace.py SPEC.md tests` prints `spec-trace: GREEN requirements covered 10/10`.

## Edge cases
| case | expected | requirement |
|---|---|---|
| first version of a model | flag `baseline`, previous rate `-` | R3 |
| drop of at least 5 points | flag `REGRESSION` | R3, R4 |
| duplicate (model, version, case, date) | `IntegrityError` | R5 |
| `passed` = 2 | `IntegrityError` | R5 |
| same seed twice | identical rows | R7 |

## Failure modes (pre-mortem)
| cause | check |
|---|---|
| a query changes and the README output goes stale | R8 compares the README to the run output |
| the regression flag stops firing | R3 expects a REGRESSION row on the fixture; R4 on the full data; R6 mutant |
| the generator drifts and the numbers change | R7 pins the row count; R8 pins every printed number |
| a dependency sneaks in | R9 |

## Latency budget
`python3 evaluate.py`: about 0.1 s wall time on one laptop, timed once. `python3 -m pytest -q`: not timed here.

## Traceability
`python3 tools/spec_trace.py --table` prints the requirement-to-test map. `python3 -m pytest -q` runs `tests/test_spec_trace.py`, which fails on any uncovered requirement or unknown tag.

## Limits
- All data is synthetic and the regressions are planted by the generator. The output shows the queries work, not how any real model behaves.
- The 5-point regression threshold is hard-coded in the query and is not significance-tested.
- SQLite has no percentile function, so p95 is a nearest-rank window query. Other engines offer `PERCENTILE_CONT`; this repo does not run on them.
- Prompt versions sort as text, so `v10` would sort before `v2`; the sample uses `v1` to `v3`.
- Flaky means pass and fail on identical model, version and case across dates; the data carries no sampling temperature.
