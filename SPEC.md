# Spec

Goal: nine documented SQL queries (five window-function and CTE queries, four analyst checks) over a warehouse of synthetic LLM eval results, each with an exact expected result on a hand-built fixture or a planted case with a control.

Inputs: `schema.sql`, the queries under `queries/`, the seeded generator in `warehouse.py` (seed 42), the planted analyst tables loaded by `load_planted`, the 14-row fixture in `tests/test_queries.py`.

Outputs: the printed report of nine result tables from `python3 evaluate.py`, kept equal to the README output block.

Success: `make test` exits 0 (every query result equals its fixture expectation and the README block equals the evaluator output), `make mutants` exits 0 (every planted SQL fault turns the suite red) and `make check` exits 0 (README block not stale).

Limits: all data is synthetic; the numbers show the queries work, not how any real model behaves. Python stdlib sqlite3 only, no network.

| step | command | what it proves |
|---|---|---|
| report | `python3 evaluate.py` | the nine queries run and print their tables |
| test suite | `make test` | query results, schema constraints and README output match in the tree and in a fresh clone |
| mutation pass | `make mutants` | each planted fault in a query or the schema turns the tests red |
| readme sync | `make regen` | the README output block is rewritten from evaluate.py output |
| judge refusal | `python3 analyst.py judge` | exit 0 on the planted data; exit 1 with a reason line when the correction is refused |
| drift check | `make check` | exit 0 only when the README output block equals the evaluator output |

## Problem
A team running evals needs to see which model or prompt version regressed, which categories fail most, where latency is worst, which cases are flaky and how the pass rate moves by week. This repo shows those five queries working on a small synthetic dataset, with a planted regression so there is something to find.

## Non-goals
- Not a measurement of any real model, prompt or client. All 3456 rows come from a seeded random generator.
- Not a scale test: about 3,500 rows in memory.
- No significance test on the regression threshold.

## Requirements
Each requirement names the command whose output decides it. A test covers a requirement with the tag `covers: R<n>` in a comment. Test counts are for the full suite of 57 tests.

- **R1** `evaluate.py` loads the synthetic rows, prints one section per query, is deterministic, and exits 0. Oracle: `python3 evaluate.py` first line is `loaded 3456 synthetic eval rows (seed 42)`; `python3 -m pytest -q -k "report_ or evaluate_command"` ends with `3 passed, 54 deselected`.
- **R2** The five queries exist in the order `pass_rate_regression`, `worst_categories`, `latency_p95`, `flaky_cases`, `weekly_trend`, each with a `-- question:` line. Oracle: `python3 -m pytest -q -k all_queries_present` ends with `1 passed, 56 deselected`.
- **R3** Each query returns its exact expected rows on a 14-row hand-built fixture. Oracle: `python3 -m pytest -q -k "test_pass_rate_regression or test_worst_categories or test_latency_p95 or test_flaky_cases or test_weekly_trend"` ends with `5 passed, 52 deselected`.
- **R4** On the synthetic data, `pass_rate_regression` flags exactly two rows as REGRESSION: alpha-7b v3 (delta -0.089) and beta-13b v3 (delta -0.284). The generator plants a version effect for beta-13b v3; the alpha-7b v3 drop follows a planted gain at v2. Oracle: `python3 evaluate.py` prints `| alpha-7b  | v3             | 384  | 0.596     | 0.685          | -0.089 | 0.685      | REGRESSION |` and `| beta-13b  | v3             | 384  | 0.430     | 0.714          | -0.284 | 0.714      | REGRESSION |`; `python3 -m pytest -q -k planted_regressions` ends with `1 passed, 56 deselected`.
- **R5** The schema rejects a duplicate natural key and a `passed` value outside 0 and 1, and creates three indexes. Oracle: `python3 -m pytest -q -k "schema_rejects or indexes_exist"` ends with `2 passed, 55 deselected`.
- **R6** A query edited so it never flags a regression gives a different result from the real one, so the regression test is not insensitive to the flag. Oracle: `python3 -m pytest -q -k mutant_regression_flag` ends with `1 passed, 56 deselected`.
- **R7** The generator is seeded: the same seed gives the same rows, a different seed gives different rows, and the default seed gives exactly 3456 rows that all load. Oracle: `python3 -m pytest -q -k "seeded_and_sized or exactly_3456"` ends with `2 passed, 55 deselected`.
- **R8** The output block in README.md equals the current `evaluate.py` output. Oracle: `python3 -m pytest -q -k readme_contains_exact_output` ends with `1 passed, 56 deselected`.
- **R9** `warehouse.py` and `evaluate.py` import only the standard library and each other. Oracle: `python3 -m pytest -q -k standard_library` ends with `1 passed, 56 deselected`.
- **R10** Every requirement in this file is covered by a tagged test and every tag names a requirement; the test command fails otherwise. Oracle: `python3 tools/spec_trace.py SPEC.md tests` prints `spec-trace: GREEN requirements covered 10/10`.

## Edge cases
| proving command | case | expected | requirement |
|---|---|---|---|
| `python3 -m pytest -q tests/test_queries.py::test_pass_rate_regression` | first version of a model | flag `baseline`, previous rate `-` | R3 |
| `python3 -m pytest -q tests/test_rules.py::test_step_drop_beyond_two_standard_errors_is_regression tests/test_rules.py::test_step_drop_within_two_standard_errors_is_inconclusive` | drop of at least 5 points and at least 2 standard errors | flag `REGRESSION` (a smaller-than-2-standard-error drop reads `INCONCLUSIVE`) | R3, R4 |
| `python3 -m pytest -q tests/test_queries.py::test_schema_rejects_duplicate_run_and_bad_passed` | duplicate (model, version, case, date) | `IntegrityError` | R5 |
| `python3 -m pytest -q tests/test_queries.py::test_schema_rejects_duplicate_run_and_bad_passed` | `passed` = 2 | `IntegrityError` | R5 |
| `python3 -m pytest -q tests/test_queries.py::test_generator_is_seeded_and_sized` | same seed twice | identical rows | R7 |

## Failure modes (pre-mortem)
| proving command | cause | check |
|---|---|---|
| `python3 -m pytest -q tests/test_readme.py::test_readme_contains_exact_output` | a query changes and the README output goes stale | R8 compares the README to the run output |
| `python3 -m pytest -q tests/test_queries.py::test_pass_rate_regression tests/test_spec_claims.py::test_the_planted_regressions_are_the_only_two_flagged_rows tests/test_queries.py::test_mutant_regression_flag_depends_on_drop` | the regression flag stops firing | R3 expects a REGRESSION row on the fixture; R4 on the full data; R6 mutant |
| `python3 -m pytest -q tests/test_queries.py::test_generator_is_seeded_and_sized tests/test_readme.py::test_readme_contains_exact_output` | the generator drifts and the numbers change | R7 pins the row count; R8 pins every printed number |
| `python3 -m pytest -q tests/test_spec_claims.py::test_code_imports_only_the_standard_library` | a dependency sneaks in | R9 |

## Latency budget
`python3 evaluate.py`: about 0.1 s wall time on one laptop, timed once. `python3 -m pytest -q`: not timed here.

## Traceability
`python3 tools/spec_trace.py --table` prints the requirement-to-test map. `python3 -m pytest -q` runs `tests/test_spec_trace.py`, which fails on any uncovered requirement or unknown tag.
