# Triage sheet: messy eval table

Input: `examples/messy_eval_results.csv`, 12 rows, four planted faults. Command: `python3 triage.py validate examples/messy_eval_results.csv --out examples/results.csv` (also `make triage`). It prints one line per fault, writes `examples/results.csv` and exits 1.

Row numbers count data rows, header excluded. One fault is reported per row.

| fault | row | how found | command | action |
|---|---|---|---|---|
| `DUPLICATE_KEY` | 4 | Same `model, prompt_version, case_id, run_date` as row 2 (`alpha-7b/v1/mat-01/2026-06-02`). The schema has the same `UNIQUE` rule. | `python3 triage.py validate examples/messy_eval_results.csv --out examples/results.csv` | Keep the run the source system marks as final, drop the other. Do not average the two. |
| `NULL_REQUIRED` | 7 | `category` is empty. Every column is `NOT NULL` in `schema.sql`. | same | Fill from the case id prefix at the source, or drop the row. Do not guess in the warehouse. |
| `OUT_OF_RANGE` | 9 | `passed` is 2. The schema allows 0 or 1 only. | same | Fix at the source. A 2 may mean a third label the schema does not know. |
| `WRONG_TYPE` | 11 | `tokens` is `12x`, not an integer. The schema alone would accept it (SQLite stores text in an INTEGER column, see `test_schema_alone_accepts_text_in_an_integer_column`), so `triage.py` checks the type itself. | same | Fix the writer that emits the value. Reload the row. |

`python3 triage.py regress examples/messy_eval_results.csv` refuses to run on this table and exits 1. Clean the four rows first.
