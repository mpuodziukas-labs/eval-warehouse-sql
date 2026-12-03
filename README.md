# eval-warehouse-sql

Proves: SQL for AI evaluation data: window functions and CTEs over an eval-results warehouse. Verify in 60s: `python3 evaluate.py`.

Where this fits: NIST AI RMF function MEASURE. Sources in SOURCES.md.

AI teams cannot tell which prompt or model version regressed, which test cases are flaky, or where latency hurts. This repo answers those questions with five documented SQL queries (window functions and CTEs) over a warehouse of LLM eval results.

## Architecture

```mermaid
flowchart LR
    SCHEMA["schema.sql: eval_results table"] --> CONN["warehouse.py: connect"]
    GEN["warehouse.py: generate_rows"] --> LOAD["warehouse.py: load"]
    CONN --> LOAD
    QDIR["queries/*.sql: five queries"] --> QRY["warehouse.py: queries"]
    LOAD --> EVAL["evaluate.py: report"]
    QRY --> EVAL
    EVAL --> REND["warehouse.py: render"]
    EVAL --> TREAD["tests/test_readme.py"]
    MUT["mutants.py"] -. edits copies, needs red .-> TQ["tests/test_queries.py"]
```

## Ticket

| Field | Value |
|---|---|
| Ticket | eval-warehouse-sql 2026-10-25 |
| Status | LIVE |
| Severity of a false pass | A regressed prompt version, a flaky case or a latency problem goes unreported because a wrong query printed plausible tables, and a team ships or keeps the regressed version. |
| Scope (in) | Five SQL queries (pass_rate_regression, worst_categories, latency_p95, flaky_cases, weekly_trend) over a seeded synthetic eval-results warehouse in SQLite, with their tests. |
| Out of scope | Real model behaviour, other SQL engines, significance testing and scale (see Limitations and Honesty Statement). |
| Owner | Michael Puodziukas, michael@puodziukas.dev |
| Opened | 2026-10-10 |
| Last verified | 2026-10-25, `\| 2026-W29 \| 432  \| 0.720     \| 0.067     \|` |
| Oracle | `python3 evaluate.py`, last line `\| 2026-W29 \| 432  \| 0.720     \| 0.067     \|`; `python3 mutants.py`, last line `mutants killed 24/24` |
| Dependencies | Runtime: Python 3 standard library only (sqlite3, datetime, pathlib, random). Test: pytest. |
| Supported platforms | macOS (both oracles measured here, rc=0); Linux through the ubuntu-latest runner in .github/workflows/ci.yml (not measured here). |

## Quick start

```bash
python3 evaluate.py
python3 mutants.py
```

## Run it in 60 seconds

Python 3 standard library only (sqlite3). No network, no model calls. It runs in well under a second.

```
python3 evaluate.py
python3 -m pip install pytest
python3 -m pytest -q
```

In a container: `docker build -t eval-warehouse-sql . && docker run --rm eval-warehouse-sql`

## What is in it

- `schema.sql`: one `eval_results` table with a natural-key constraint, CHECK constraints, and three indexes.
- `warehouse.py`: seeded generator, loader, query runner, table renderer.
- `queries/`: the five queries, each with a `-- question:` line.
- `tests/`: every query's exact result asserted on a 14-row hand-built fixture, a schema test, a mutant test, and a check that this README matches the command output.

## Output of `python3 evaluate.py`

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
```

## Normal procedure

1. From the repo root run `python3 evaluate.py`. It builds an in-memory SQLite warehouse from the seeded generator, runs the five queries in file-name order and prints the row count line followed by one section per query. It exits with code zero.
2. Read the sections. Each one is the query name, the question the query answers and a result table. In `pass_rate_regression` the `flag` column reads baseline for the first version of a model, REGRESSION when the pass rate fell by at least five points against the previous version of the same model, and ok otherwise.
3. PASS means the printed output equals the block under "Output of `python3 evaluate.py`" above, which `tests/test_readme.py` asserts. The last line of a passing run is quoted here:

```text
| 2026-W29 | 432  | 0.720     | 0.067     |
```

4. Run `python3 mutants.py` to prove the tests can fail. It copies the repo to a temporary directory, applies each planted edit to a query, `schema.sql` or `warehouse.py`, and requires the matching test file to go red. PASS ends with `mutants killed 24/24`.

## Abnormal procedure

| Symptom | Cause | Action | Oracle |
|---|---|---|---|
| `tests/test_readme.py` fails with "README output drifted" | The generator, a query or the renderer changed, so the output no longer equals the block in this README | Run `python3 evaluate.py`, compare with the block, then fix the code or paste the new output into the block | `python3 -m pytest -q tests/test_readme.py` |
| `evaluate.py` stops with a `KeyError` on `name` or `question` | A file in `queries/` has no `-- name:` or no `-- question:` header line | Add the missing header line to that query file | `python3 evaluate.py` |
| `evaluate.py` stops with an integrity error while loading | A row breaks the natural-key or a CHECK constraint in `schema.sql` | Read the constraint in `schema.sql` and fix the generator or the row | `python3 evaluate.py` |
| `mutants.py` prints a LIVE line | A query or schema edit that the tests do not detect, which is a gap in `tests/test_queries.py` | Add or tighten an assertion until that line prints RED | `python3 mutants.py` |
| `mutants.py` prints `control FAIL` or `pattern matched` | The unmodified tests fail in the copy (for example pytest is missing), or the source text a mutant targets has moved | Run `python3 -m pip install pytest`, or update the pattern in `mutants.py` | `python3 mutants.py` |

## Emergency procedure

The gate printed its tables but a downstream reading disagrees: a query returned a wrong flag, rank or number that someone acted on.

1. Freeze: stop using the output of that query for decisions, and record the repo commit and the query name.
2. Replay: add rows to the hand-built fixture in `tests/test_queries.py` that reproduce the wrong result, with the exact expected output. Fix the SQL file in `queries/`, add a mutant to `mutants.py`, then run `python3 evaluate.py`, `python3 -m pytest -q` and `python3 mutants.py` and expect the README block to match and every mutant count N/N.
3. Tell: the owner (michael@puodziukas.dev) and every team that reads this report. Name the query and the Limitations item that covers it.

## Honesty Statement

All data is synthetic, drawn from a seeded random generator with a planted regression and planted flaky cases. Nothing here comes from a real model, a real prompt, or a client. The numbers show that the queries work, not how any real model behaves.

## Limitations

- SQLite has no percentile function, so p95 uses a nearest-rank window query; other engines offer `PERCENTILE_CONT`.
- Prompt versions sort as text, so `v10` would sort before `v2`; the sample uses `v1` to `v3`.
- The 5-point regression threshold is hard-coded in the query and is not significance-tested.
- Flaky means pass and fail on identical model, version, and case across dates; the data carries no sampling temperature.
- About 3,500 rows in memory; this is not a scale test.
- The pytest suite is not part of the evidence below and was not run for this restructuring.

## Architecture

| Path | Role | Lines |
|---|---|---|
| `schema.sql` | The `eval_results` table, constraints and indexes | 16 |
| `warehouse.py` | Seeded generator, loader, query runner, table renderer | 69 |
| `evaluate.py` | The oracle: generates, loads, runs every query and prints the report | 16 |
| `mutants.py` | Mutation check: edits copies of the source and requires red tests | 83 |
| `queries/01_pass_rate_regression.sql` | Version-over-version pass rate with a regression flag | 21 |
| `queries/02_worst_categories.sql` | Categories ordered by pass rate | 7 |
| `queries/03_latency_p95.sql` | Nearest-rank p95 latency per model | 12 |
| `queries/04_flaky_cases.sql` | Cases that both pass and fail on one model and version | 8 |
| `queries/05_weekly_trend.sql` | Weekly pass rate with week-over-week delta | 12 |
| `tests/test_queries.py` | Exact query results on a hand-built fixture, schema tests | 108 |
| `tests/test_readme.py` | Checks this README holds the exact command output | 23 |

Data flow:

1. `evaluate.py` builds an in-memory SQLite database from `schema.sql` and loads the seeded rows from `warehouse.py`.
2. `warehouse.py` reads the query files in `queries/` in file-name order and takes the name and question from the header lines.
3. `evaluate.py` runs each query and prints the question and the rendered table.
4. `tests/test_readme.py` requires the printed report to appear in this README.
5. `mutants.py` edits copies of the queries, the schema and `warehouse.py` and requires the tests to go red.

## Test and mutation evidence

Measured on 2026-10-25 on macOS by running both oracles from the repo root. Each exited with code zero (rc=0). Last line of `python3 evaluate.py`:

```text
| 2026-W29 | 432  | 0.720     | 0.067     |
```

Last line of `python3 mutants.py`:

```text
mutants killed 24/24
```

## Change log

| Date | Change | Oracle after |
|---|---|---|
| 2026-10-25 | Additive restructuring to the README standard: sections added, no old line altered | `python3 evaluate.py` last line `\| 2026-W29 \| 432  \| 0.720     \| 0.067     \|`; `python3 mutants.py` last line `mutants killed 24/24` |
| 2026-10-10 | First commits (date from the repo git log) | none: no oracle output was recorded for those commits |

## License

MIT, see [LICENSE](LICENSE).
