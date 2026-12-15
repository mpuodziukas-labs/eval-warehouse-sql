# eval-warehouse-sql

Shows: SQL for AI evaluation data: window functions and CTEs over an eval-results warehouse. Run it in 60s: `python3 evaluate.py`.

Result: `python3 -m pytest -q` prints `23 passed`.

AI teams cannot tell which prompt or model version regressed, which test cases are flaky, or where latency hurts. This repo answers those questions with five documented SQL queries (window functions and CTEs) over a warehouse of LLM eval results.

## Run it in 60 seconds

Python 3 standard library only (sqlite3). No network, no model calls. It runs in well under a second.

```
python3 evaluate.py
python3 -m pip install --require-hashes -r requirements-dev.txt
python3 -m pytest -q
```

## What is in it

- `schema.sql`: one `eval_results` table with a natural-key constraint, CHECK constraints, and three indexes.
- `warehouse.py`: seeded generator, loader, query runner, table renderer.
- `queries/`: the five queries, each with a `-- question:` line.
- `tests/`: every query's exact result asserted on a 14-row hand-built fixture, a schema test, a mutant test, and a check that this README matches the command output.

## Output of `python3 evaluate.py`

<!-- results:start -->
```
loaded 3456 synthetic eval rows (seed 42)

## pass_rate_regression
Which model and prompt version dropped at least 5 points of pass rate versus its previous version?

| model     | prompt_version | runs | pass_rate | prev_pass_rate | delta  | flag       |
|-----------|----------------|------|-----------|----------------|--------|------------|
| alpha-7b  | v1             | 384  | 0.607     | -              | -      | baseline   |
| alpha-7b  | v2             | 384  | 0.685     | 0.607          | 0.078  | ok         |
| alpha-7b  | v3             | 384  | 0.596     | 0.685          | -0.089 | REGRESSION |
| beta-13b  | v1             | 384  | 0.714     | -              | -      | baseline   |
| beta-13b  | v2             | 384  | 0.714     | 0.714          | 0.000  | ok         |
| beta-13b  | v3             | 384  | 0.430     | 0.714          | -0.284 | REGRESSION |
| gamma-70b | v1             | 384  | 0.789     | -              | -      | baseline   |
| gamma-70b | v2             | 384  | 0.820     | 0.789          | 0.031  | ok         |
| gamma-70b | v3             | 384  | 0.792     | 0.820          | -0.029 | ok         |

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

## Honesty Statement

All data is synthetic, drawn from a seeded random generator with a planted regression and planted flaky cases. Nothing here comes from a real model, a real prompt, or a client. The numbers show that the queries work, not how any real model behaves.

## Limitations

- SQLite has no percentile function, so p95 uses a nearest-rank window query; other engines offer `PERCENTILE_CONT`.
- Prompt versions sort as text, so `v10` would sort before `v2`; the sample uses `v1` to `v3`.
- The 5-point regression threshold is hard-coded in the query and is not significance-tested.
- Flaky means pass and fail on identical model, version, and case across dates; the data carries no sampling temperature.
- About 3,500 rows in memory; this is not a scale test.
