# Risk brief

All data is synthetic and the analyst cases were planted by the author. This brief shows what the checks do on that data. It makes no claim about real models.

## Limits first: what the checks do not detect

- A slow slide. Each version is compared with the previous one only. Two steps of 0.04 pass a 0.05 rule while the pair has lost 0.08 (false pass below).
- Small samples. The 0.05 threshold has no significance test. With 10 runs one flipped run moves the rate by 0.10 (false fail below).
- Nothing blocks a promotion by itself. `python3 evaluate.py` exits 0 when it prints `REGRESSION`. `make gate` exits 1, but the repo wires it into no pipeline.
- Text in a number column. The schema accepts `12x` in `tokens` (SQLite type affinity). Only `triage.py` rejects it, and only for CSV input.
- Prompt versions must look like `v<number>`. Another naming scheme (`2026-12-a`) would sort wrongly.
- The chi-square check covers two arms and assumes independent units. The judge correction has no interval.
- A query that is wrong in the same way as its hand-computed expectation (README, Failure modes).

## What can go wrong and how the repo detects it

| risk | detector | evidence |
|---|---|---|
| A version gets worse by 0.05 or more | `pass_rate_regression` flag | `python3 evaluate.py` |
| Overall rate reverses inside every category | `simpson_reversal`, control case stays 0 | `tests/test_analyst.py` |
| Assignment is not 50/50 | `sample_ratio`, flag `SRM` at p < 0.001 | `python3 evaluate.py` |
| A join multiplies rows | `join_fanout` guard `FANOUT` | `python3 evaluate.py` |
| The judge is near chance or poorly calibrated | `judge_corrected` refuses, exit 1 | `python3 analyst.py judge` |
| A table has bad rows | `triage.py validate` | `docs/triage.md` |
| A check silently stops working | 18 planted faults, suite must go red | `make mutants` |
| Documented output goes stale | README block compared with output | `make check` |

## False pass

Input: `examples/false_pass.csv`, 150 rows, one model, three versions of 50 runs each. Pass counts 40, 38, 36.

```
$ make false-pass
loaded 150 rows from examples/false_pass.csv

| model    | prompt_version | runs | pass_rate | prev_pass_rate | delta  | flag     |
|----------|----------------|------|-----------|----------------|--------|----------|
| delta-3b | v1             | 50   | 0.800     | -              | -      | baseline |
| delta-3b | v2             | 50   | 0.760     | 0.800          | -0.040 | ok       |
| delta-3b | v3             | 50   | 0.720     | 0.760          | -0.040 | ok       |
```

The check accepts it. The pass rate fell from 0.800 to 0.720, and no row is flagged. Compare `v3` with `v1` by hand, or add a rule on the gap to the first version. Pinned by `test_false_pass_cumulative_drop_is_not_flagged`.

## False fail

Input: `examples/false_fail.csv`, 20 rows, one model, two versions of 10 runs each. Pass counts 8 and 7.

```
$ make false-fail
loaded 20 rows from examples/false_fail.csv

| model   | prompt_version | runs | pass_rate | prev_pass_rate | delta  | flag       |
|---------|----------------|------|-----------|----------------|--------|------------|
| echo-3b | v1             | 10   | 0.800     | -              | -      | baseline   |
| echo-3b | v2             | 10   | 0.700     | 0.800          | -0.100 | REGRESSION |
```

The check flags it. One run out of ten changed. That is within what a small sample can do by chance, so a hold here is a false alarm. Re-run on more cases first. Pinned by `test_false_fail_one_run_flip_is_flagged`.

## Residual risk

Slow slides and small-sample flags remain open: no rule in the repo closes either one. Real data may break the assumptions the synthetic data meets, such as independent units and a stable prompt-version order. Bad rows are caught only when a table passes through `triage.py`.

## One policy case worked through

Policy: a version flagged `REGRESSION` is held until the eval owner signs off (`docs/decision-memo.md`).

```
$ python3 evaluate.py | grep REGRESSION
| alpha-7b  | v3             | 384  | 0.596     | 0.685          | -0.089 | REGRESSION |
| beta-13b  | v3             | 384  | 0.430     | 0.714          | -0.284 | REGRESSION |
```

- `beta-13b v3`: 384 runs, delta -0.284. Hold. The repo prints the standard error of each step (unpooled, from the two rates and run counts):

```
$ python3 evaluate.py --se
alpha-7b v2 delta +0.078 se 0.034 z +2.3
alpha-7b v3 delta -0.089 se 0.034 z -2.6
beta-13b v2 delta +0.000 se 0.033 z +0.0
beta-13b v3 delta -0.284 se 0.034 z -8.3
gamma-70b v2 delta +0.031 se 0.029 z +1.1
gamma-70b v3 delta -0.029 se 0.029 z -1.0
```

  `beta-13b v3` sits at z -8.3, so it is not the small-sample false alarm shown above. `alpha-7b v3` sits at z -2.6, a weaker case.
- `alpha-7b v3`: delta -0.089 against `v2`. Hold, then read the table: `v3` at 0.596 sits next to `v1` at 0.607. The flag is `v2` being high (0.685), so the review question is whether `v2` was a good run, not whether `v3` broke.
- `gamma-70b v3`: delta -0.029, flag `ok`. Promote. This is still a drop, and a drop under 0.05 is not flagged.

The query tells the owner which versions to look at. It does not tell the owner why.
