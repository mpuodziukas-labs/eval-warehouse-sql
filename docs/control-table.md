# Control table

Each row maps to one AI RMF 1.0 subcategory. "Maps to" is a claim about what the command checks, not a claim of conformity. All data is synthetic. Run from the repo root. The time in the `make test` line varies.

| control | NIST AI RMF id | what it checks | command | expected output |
|---|---|---|---|---|
| Query results match hand-built fixture | MEASURE 2.1 | Every query's exact result on a 14-row fixture, planted cases with controls, schema constraints, README block | `make test` | `39 passed in 1.06s` |
| Checks are shown to bite | MEASURE 2.13 | Each of 16 planted faults in a query, the schema or the triage script turns the suite red | `make mutants` | `mutants killed 16/16` |
| Regression gate has teeth | MEASURE 2.3 | The nine-table report prints, then exit 1 if any version row reads `REGRESSION` (2 on the seeded data), exit 0 if none | `make gate` | `gate: FAIL, 2 REGRESSION rows` printed last by the script, exit 1; make then prints `make: *** [gate] Error 1` |
| Documented output is not stale | MEASURE 2.1 | README results block equals the evaluator output | `make check && echo readme-in-sync` | `readme-in-sync` |
| Judge correction refuses weak calibration | MEASURE 2.5 | Exit 0 and a corrected rate on planted data; exit 1 with a `REFUSED` line when calibration is thin (`tests/test_analyst.py`) | `python3 analyst.py judge` | `\| 100   \| 100   \| 0.720       \| 0.820       \| 0.300    \| 0.222     \| ok     \|` |
| Bad rows are named before use | MAP 2.3 | Duplicate key, null, out-of-range and wrong-type rows in `examples/messy_eval_results.csv`; exits 1 | `python3 triage.py validate examples/messy_eval_results.csv --out examples/results.csv` | `4 faults in 12 rows, wrote examples/results.csv` |
| Known false pass is reproducible | MEASURE 1.2 | A 0.08 slide in two steps of 0.04 passes the 0.05 rule | `python3 triage.py regress examples/false_pass.csv` | `\| delta-3b \| v3             \| 50   \| 0.720     \| 0.760          \| -0.040 \| ok       \|` |
| Known false fail is reproducible | MEASURE 1.2 | A one-run change in a 10-run sample is flagged | `python3 triage.py regress examples/false_fail.csv` | `\| echo-3b \| v2             \| 10   \| 0.700     \| 0.800          \| -0.100 \| REGRESSION \|` |
