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
