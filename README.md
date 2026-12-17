# eval-warehouse-sql

Shows: SQL for AI evaluation data: window functions and CTEs over an eval-results warehouse. Run it in 60s: `python3 evaluate.py`.

[![CI](https://github.com/mpuodziukas-labs/eval-warehouse-sql/actions/workflows/ci.yml/badge.svg)](https://github.com/mpuodziukas-labs/eval-warehouse-sql/actions/workflows/ci.yml)

```
python3 evaluate.py
```

Built with AI coding agents that I directed; I set the design and reviewed every change.

<!-- if-then:begin sha=aba3d045 -->
Hold a model or prompt version whose pass rate regressed against the previous version

| if | then | expect |
|---|---|---|
| you want to see the gate flag the planted regressions in the seeded data | run `python3 evaluate.py --gate` | exit 1, last lines below |

```text
What is the judge's pass rate after correcting for its measured sensitivity and specificity?
| n_pos | n_neg | sensitivity | specificity | observed | corrected | status |
|-------|-------|-------------|-------------|----------|-----------|--------|
| 100   | 100   | 0.720       | 0.820       | 0.300    | 0.222     | ok     |
gate: FAIL, 2 REGRESSION, 0 DRIFT, 0 INCONCLUSIVE rows
```

| caught | limit |
|---|---|
| 2 rows read REGRESSION on the seeded data and the gate exits 1 | the rule reads the overall pass rate, so a change in item mix can hide a category drop or fake a regression |

Exit 1 here is the gate holding this repo's own planted cases. It does not grade any other result.
<!-- if-then:end -->

Result: `python3 -m pytest -q` prints `57 passed`.

## Quickstart

```
make test
```

Prints `57 passed`. The selftest is `make selftest`. It plants 24 faults in a temporary copy, one at a time. The suite must go red for each (`mutants killed 24/24`).

## Read this as

- Engineer: [docs/decision-memo.md](docs/decision-memo.md), the one-page decision, threshold and evidence command.
- Analyst: [docs/triage.md](docs/triage.md), the messy-table triage sheet with the four planted faults.
- Auditor: [docs/control-table.md](docs/control-table.md), controls with the command and real output for each (limits in [docs/risk-brief.md](docs/risk-brief.md)).

AI teams cannot tell which prompt or model version regressed, which test cases are flaky, or where latency hurts. This repo answers those questions with five documented SQL queries (window functions and CTEs) over a warehouse of LLM eval results. Four more queries check the mistakes an analyst catches before a number reaches a dashboard. They cover a Simpson reversal, a sample ratio mismatch, a join fan-out and an uncorrected judge.

Spec: `SPEC.md` lists each requirement with its command and printed line; `python3 tools/spec_trace.py --table` shows which test covers which.

## Running the queries

Python 3 standard library only (sqlite3). No network, no model calls. `python3 evaluate.py` took about 0.1 s of wall time on one laptop (timed once, not benchmarked).

```
python3 evaluate.py
python3 -m pip install --require-hashes -r requirements-dev.txt
python3 -m pytest -q
```

## What is in it

- `schema.sql`: one `eval_results` table with a natural-key constraint, CHECK constraints, and three indexes, plus six small tables that hold the planted analyst cases (see `docs/decisions/0001-new-tables-not-new-rows.md`).
- `warehouse.py`: seeded generator, loaders, query runner, table renderer.
- `python3 evaluate.py --gate` (or `make gate`) prints the report. It exits 1 when any row reads `REGRESSION` or `DRIFT`. It exits 3 when the only flags are `INCONCLUSIVE`. It exits 0 otherwise. The plain run still exits 0. CI runs it on the seeded data and requires the exit 1.
- `python3 evaluate.py --se` prints, for each version step, the pass-rate delta, its standard error and delta / se.
- `analyst.py`: the chi-square p-value used by `sample_ratio`, and `python3 analyst.py judge`, which exits 1 with a reason line when the judge correction is refused.
- `queries/`: the nine queries, each with a `-- question:` line.
- `tests/`: the suite. It asserts every query's exact result on a 14-row hand-built fixture. It runs the planted analyst cases with a control for each. It adds a schema test and a mutant test. A last check confirms that this README matches the command output.
- `triage.py` and `examples/`: a messy eval table with four planted faults, two item-mix inputs the regression query gets wrong, and the `make triage`, `make false-pass`, `make false-fail` targets.
- `mutants.json`: twenty-four planted faults; `make mutants` runs each on a temporary copy and the suite must go red for every one.

## Output of `python3 evaluate.py`

<!-- results:start -->
```
loaded 3456 synthetic eval rows (seed 42)

## pass_rate_regression
Which model and prompt version dropped at least 5 points versus its previous version or its best earlier version, by at least 2 standard errors?

| model     | prompt_version | runs | pass_rate | prev_pass_rate | delta  | best_prior | flag       |
|-----------|----------------|------|-----------|----------------|--------|------------|------------|
| alpha-7b  | v1             | 384  | 0.607     | -              | -      | -          | baseline   |
| alpha-7b  | v2             | 384  | 0.685     | 0.607          | 0.078  | 0.607      | ok         |
| alpha-7b  | v3             | 384  | 0.596     | 0.685          | -0.089 | 0.685      | REGRESSION |
| beta-13b  | v1             | 384  | 0.714     | -              | -      | -          | baseline   |
| beta-13b  | v2             | 384  | 0.714     | 0.714          | 0.000  | 0.714      | ok         |
| beta-13b  | v3             | 384  | 0.430     | 0.714          | -0.284 | 0.714      | REGRESSION |
| gamma-70b | v1             | 384  | 0.789     | -              | -      | -          | baseline   |
| gamma-70b | v2             | 384  | 0.820     | 0.789          | 0.031  | 0.789      | ok         |
| gamma-70b | v3             | 384  | 0.792     | 0.820          | -0.029 | 0.820      | ok         |

## worst_categories
Which task categories fail most often across every model and version?

| category   | runs | pass_rate |
|------------|------|-----------|
| reasoning  | 576  | 0.503     |
| math       | 576  | 0.578     |
| code       | 576  | 0.682     |
| extraction | 576  | 0.734     |
| summarize  | 576  | 0.792     |

## latency_p95
What is each model's p95 latency (nearest rank) in milliseconds?

| model     | runs | p95_ms |
|-----------|------|--------|
| gamma-70b | 1152 | 1222   |
| beta-13b  | 1152 | 525    |
| alpha-7b  | 1152 | 352    |

## flaky_cases
Which cases both pass and fail on the same model and prompt version? Closest to a coin flip first, top 10.

| model    | prompt_version | case_id | runs | passes |
|----------|----------------|---------|------|--------|
| alpha-7b | v1             | cod-05  | 8    | 4      |
| alpha-7b | v1             | cod-06  | 8    | 4      |
| alpha-7b | v1             | mat-02  | 8    | 4      |
| alpha-7b | v1             | mat-06  | 8    | 4      |
| alpha-7b | v1             | rea-00  | 8    | 4      |
| alpha-7b | v1             | rea-06  | 8    | 4      |
| alpha-7b | v1             | rea-07  | 8    | 4      |
| alpha-7b | v1             | saf-07  | 8    | 4      |
| alpha-7b | v2             | cod-07  | 8    | 4      |
| alpha-7b | v2             | ext-02  | 8    | 4      |

## weekly_trend
How does the overall pass rate move week over week?

| week     | runs | pass_rate | wow_delta |
|----------|------|-----------|-----------|
| 2026-W22 | 432  | 0.671     | -         |
| 2026-W23 | 432  | 0.699     | 0.028     |
| 2026-W24 | 432  | 0.688     | -0.012    |
| 2026-W25 | 432  | 0.685     | -0.002    |
| 2026-W26 | 432  | 0.681     | -0.005    |
| 2026-W27 | 432  | 0.667     | -0.014    |
| 2026-W28 | 432  | 0.653     | -0.014    |
| 2026-W29 | 432  | 0.720     | 0.067     |

## simpson_reversal
Does model B beat model A overall yet lose in every category because the category mix differs?

| scenario | level   | rate_a | rate_b | b_minus_a | reversal |
|----------|---------|--------|--------|-----------|----------|
| control  | overall | 0.600  | 0.637  | 0.037     | 0        |
| control  | easy    | 0.900  | 0.925  | 0.025     | -        |
| control  | hard    | 0.300  | 0.350  | 0.050     | -        |
| planted  | overall | 0.367  | 0.733  | 0.367     | 1        |
| planted  | easy    | 0.900  | 0.800  | -0.100    | -        |
| planted  | hard    | 0.300  | 0.200  | -0.100    | -        |

## sample_ratio
Does the observed arm split match the planned 50/50 split, or is the assignment broken (p < 0.001)?

| experiment       | n_a  | n_b  | chi_sq  | p_value | flag |
|------------------|------|------|---------|---------|------|
| even_5040_4960   | 5040 | 4960 | 0.640   | 0.424   | ok   |
| skewed_5500_4500 | 5500 | 4500 | 100.000 | 0.000   | SRM  |

## join_fanout
Does joining runs to their annotations change the pass rate because one run matches several annotation rows?

| variant            | rows_before | rows_after | pass_rate | guard  |
|--------------------|-------------|------------|-----------|--------|
| fanout_join        | 100         | 220        | 0.818     | FANOUT |
| no_join            | 100         | 100        | 0.600     | ok     |
| preaggregated_join | 100         | 100        | 0.600     | ok     |

## judge_corrected
What is the judge's pass rate after correcting for its measured sensitivity and specificity?

| n_pos | n_neg | sensitivity | specificity | observed | corrected | status |
|-------|-------|-------------|-------------|----------|-----------|--------|
| 100   | 100   | 0.720       | 0.820       | 0.300    | 0.222     | ok     |
```
<!-- results:end -->

## The four analyst checks

Each check has one query, one planted case in synthetic data, a test that fails without the check and a mutant that the test kills. Numbers below are the printed output above.

- `simpson_reversal`: in the planted table model B beats model A overall (0.733 against 0.367). It loses in both categories (easy 0.800 against 0.900, hard 0.200 against 0.300) because B ran mostly on easy cases. The flag is 1. The control table, where B wins both categories, prints 0.
- `sample_ratio`: planned split 50/50. Counts of 5500 and 4500 give chi-square 100.000 and a p-value near 1.5e-23, flagged `SRM`. Counts of 5040 and 4960 give 0.640 and p = 0.424, flagged `ok`. The p-value is `math.erfc(sqrt(x / 2))`.
- `join_fanout`: 100 runs, 60 pass, so the true rate is 0.600. Joined row by row to a table with several annotations per run, the query sees 220 rows and reads 0.818, and the guard prints `FANOUT`. Pre-aggregating the annotations first keeps 100 rows and reads 0.600.
- `judge_corrected`: the judge has sensitivity 0.720 and specificity 0.820 on a 200-row calibration table. Its raw pass rate on the scored set is 0.300, the corrected rate is 0.222 and the true rate, known by construction, is 0.200. `python3 analyst.py judge` exits 1 with a reason line when `sensitivity + specificity - 1 <= 0.05` or either calibration class has under 50 rows.

## Records

- Decision: [docs/decisions/0005-regression-needs-size-and-significance.md](docs/decisions/0005-regression-needs-size-and-significance.md), why a drop needs both size and significance.
- Status: [docs/status/STATUS-EXAMPLE.md](docs/status/STATUS-EXAMPLE.md), the measured state, SWOT and next steps.

## Honesty Statement

All data is synthetic, drawn from a seeded random generator with a planted regression and planted flaky cases. Nothing here comes from a real model, a real prompt, or a client. The numbers show that the queries return the planted rows, not how any real model behaves.

## Limitations

- SQLite has no percentile function, so p95 uses a nearest-rank window query; other engines offer `PERCENTILE_CONT`.
- Prompt versions must look like `v<number>`; the previous version is chosen by the number, so `v10` follows `v9`.
- The 5-point threshold and the 2-standard-error multiple are hard-coded in the query. A drop that clears the threshold but not the multiple reads `INCONCLUSIVE`.
- The rule reads the overall pass rate, so a change in item mix can hide a category drop or fake a regression (`make false-pass`, `make false-fail`).
- Flaky means pass and fail on identical model, version, and case across dates; the data carries no sampling temperature.
- Seeded synthetic data and a hand-built 14-row fixture only; no production traffic.
- Single node: one in-memory SQLite database, about 3,500 rows. This is not a scale test.
- The analyst cases are synthetic, and the author planted them. They show that each check fires and stays quiet on a control. They do not show how often the mistake occurs in real data.
- The chi-square test assumes independent units; clustered assignment (for example several runs per user) breaks that.
- The judge correction assumes the judge's error rates on the calibration set carry over to the scored set. The corrected rate has no interval: it ignores calibration-sample uncertainty (see `docs/decisions/0003-refuse-uncertain-judge-correction.md`).
- The standard error behind `INCONCLUSIVE` and `--se` treats each run as an independent proportion; clustered cases (several runs of one case) make it too small.
- This is a control template, not an operating control: it has no named owner, and its evidence is not signed.

## Trade-offs

- Chose SQL window functions and CTEs in one file per query over a Python dataframe layer. The point is query logic a reviewer can read. Cost: no engine-portable percentile, so p95 is a nearest-rank workaround.
- Chose a stdlib `math.erfc` p-value over scipy, because the repo has no runtime dependencies. The README output must also be byte-stable. Cost: valid for two arms only (`docs/decisions/0002-chi-square-via-erfc-stdlib.md`).
- Chose to refuse the judge correction on thin or near-chance calibration over always printing a number. A number without its precondition misleads. Cost: legitimate small calibration sets get exit 1 and no value (`docs/decisions/0003-refuse-uncertain-judge-correction.md`).
- Chose planted cases in their own tables over extra rows in `eval_results`. That keeps the first five results reproducible. Cost: six extra tables and a second loader (`docs/decisions/0001-new-tables-not-new-rows.md`).
- Chose a hand-built 14-row fixture beside the seeded warehouse. Expected values stay independent of the code under test. Cost: the fixture does not exercise scale (`docs/decisions/0004-seeded-data-and-hand-built-fixture.md`).

## Failure modes

- False pass, a query that never flags: a regression threshold loosened to `-0.99` leaves every row `ok`. Caught by mutant "regression threshold loosened" and `test_pass_rate_regression`.
- False pass, wrong ordering or rank: `p95` computed at the median rank, or worst categories sorted best first. Caught by mutants "p95 rank becomes median" and "worst categories sorted best first".
- False pass, an analyst check that cannot fire: reversal comparison dropped, planned split changed, pre-aggregation removed, correction missing its minus one. Each is a mutant in `mutants.json`, and each check has a control case that must stay quiet (`test_simpson_reversal_flag_on_planted_not_on_control`, `test_sample_ratio_flags_skew_not_control`).
- False fail, README drift: the generator or a query changes and the printed block is stale. Caught by `test_readme_contains_exact_output` and `make check`; fix with `make regen`.
- False fail, a refusal that is correct: a calibration class under 50 rows exits 1 by design (`test_judge_refuses_small_calibration_with_exit_1_and_reason`). The refusal is the result, not a bug.
- Not caught: a query that is wrong in the same way as its hand-computed expectation, and any real-data behaviour (all data is synthetic).

## Prior art

- Pearson chi-square goodness-of-fit test, the standard method behind `sample_ratio`; here reduced to one degree of freedom and a closed-form tail.
- `welpo/srm` (public sample ratio mismatch calculator, found with `gh search repos "sample ratio mismatch"`): a standalone calculator. This repo runs the check as a SQL query over assignment tables with a control case.
- `confident-ai/deepeval` (public LLM evaluation framework, found with `gh search repos "llm evaluation"`): scores model outputs in Python. This repo works on the stored results afterwards. It asks where they regressed and which analyst mistakes could corrupt the reading.
- Rogan-Gladen estimator (Rogan and Gladen, 1978) for correcting a rate measured with an imperfect test; used in `judge_corrected` with refusal rules added.

Ideas only, no code taken. Decision records: `docs/decisions/`.
