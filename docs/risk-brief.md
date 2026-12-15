# Risk brief

All data is synthetic and the analyst cases were planted by the author. This brief shows what the checks do on that data. It makes no claim about real models.

## Limits first: what the checks do not detect

- Item mix. The regression query reads the overall pass rate only. A category can fall while the total rises (false pass below), and a shift toward harder items can read as a regression with no change in any category (false fail below). Reproduce both with `make false-pass` and `make false-fail`.
- The multiple of the standard error is a fixed choice. A drop of 0.05 or more that falls short of it reads `INCONCLUSIVE`, and `make gate` exits 3. That holds a change that may be fine until a larger run exists.
- Nothing blocks a promotion by itself. `python3 evaluate.py` exits 0 when it prints `REGRESSION`. CI runs `make gate` on the seeded data, but the repo wires it into no release pipeline.
- Text in a number column. The schema accepts `12x` in `tokens` (SQLite type affinity). Only `triage.py` rejects it, and only for CSV input.
- Prompt versions must look like `v<number>`. Another naming scheme (`2026-12-a`) would sort wrongly.
- The chi-square check covers two arms and assumes independent units. The judge correction has no interval.
- A query that is wrong in the same way as its hand-computed expectation (README, Failure modes).

## What can go wrong and how the repo detects it

| risk | detector | evidence |
|---|---|---|
| A version gets worse by 0.05 or more against the previous one | `pass_rate_regression` flag `REGRESSION` | `python3 evaluate.py` |
| A slow slide, each step under 0.05 | the same query, flag `DRIFT` against the best earlier version | `python3 -m pytest -q tests/test_rules.py` |
| A drop within sampling noise | the same query, flag `INCONCLUSIVE`, gate exit 3 | `python3 -m pytest -q tests/test_rules.py` |
| Overall rate reverses inside every category | `simpson_reversal`, control case stays 0 | `python3 -m pytest -q tests/test_analyst.py` |
| Uneven split or a join that multiplies rows | `sample_ratio` flag `SRM`, `join_fanout` guard `FANOUT` | `python3 evaluate.py` |
| The judge is near chance or poorly calibrated | `judge_corrected` refuses, exit 1 | `python3 analyst.py judge` |
| A table has bad rows | `triage.py validate` | `docs/triage.md` |
| A check silently stops working, or the README goes stale | planted faults must turn the suite red; README block compared with output | `make mutants`, `make check` |

## False pass

Input: `examples/false_pass.csv`, one model, two versions. The overall rate rises while math falls.

```
$ make false-pass
loaded 200 rows from examples/false_pass.csv

by category (the regression query does not read this)

| model    | prompt_version | category  | runs | pass_rate |
|----------|----------------|-----------|------|-----------|
| delta-3b | v1             | math      | 50   | 0.500     |
| delta-3b | v1             | summarize | 50   | 0.900     |
| delta-3b | v2             | math      | 20   | 0.300     |
| delta-3b | v2             | summarize | 80   | 0.850     |

regression query

| model    | prompt_version | runs | pass_rate | prev_pass_rate | delta | best_prior | flag     |
|----------|----------------|------|-----------|----------------|-------|------------|----------|
| delta-3b | v1             | 100  | 0.700     | -              | -     | -          | baseline |
| delta-3b | v2             | 100  | 0.740     | 0.700          | 0.040 | 0.700      | ok       |
```

The check accepts it (`make false-pass`). Math fell from 0.500 to 0.300, and the version reads `ok` because summarize carries more of the runs. Read the category table before promoting. Pinned by `test_false_pass_item_mix_hides_a_category_drop`. The earlier false pass, a slide of small steps, is now flagged `DRIFT` (`test_slow_slide_of_small_steps_is_flagged_as_drift`).

## False fail

Input: `examples/false_fail.csv`, one model, two versions. No category changes, and the overall rate falls.

```
$ make false-fail
loaded 200 rows from examples/false_fail.csv

by category (the regression query does not read this)

| model   | prompt_version | category  | runs | pass_rate |
|---------|----------------|-----------|------|-----------|
| echo-3b | v1             | math      | 20   | 0.400     |
| echo-3b | v1             | summarize | 80   | 0.900     |
| echo-3b | v2             | math      | 80   | 0.400     |
| echo-3b | v2             | summarize | 20   | 0.900     |

regression query

| model   | prompt_version | runs | pass_rate | prev_pass_rate | delta  | best_prior | flag       |
|---------|----------------|------|-----------|----------------|--------|------------|------------|
| echo-3b | v1             | 100  | 0.800     | -              | -      | -          | baseline   |
| echo-3b | v2             | 100  | 0.500     | 0.800          | -0.300 | 0.800      | REGRESSION |
```

The check flags it (`make false-fail`). Both categories hold their rates, 0.400 and 0.900. The run mix moved toward math, so the total fell. A hold here is a false alarm. Pinned by `test_false_fail_item_mix_shift_reads_as_regression`. The earlier false fail, a one-run flip in a small sample, now reads `INCONCLUSIVE`.

## Residual risk

Item-mix changes remain open: no rule in the repo compares like with like by category. Real data may break the assumptions the synthetic data meets, such as independent units and a stable prompt-version order. Bad rows are caught only when a table passes through `triage.py`.

## One policy case worked through

Policy: a version flagged `REGRESSION` or `DRIFT` is held until the eval owner signs off (`docs/decision-memo.md`).

```
$ python3 evaluate.py | grep REGRESSION
| alpha-7b  | v3             | 384  | 0.596     | 0.685          | -0.089 | 0.685      | REGRESSION |
| beta-13b  | v3             | 384  | 0.430     | 0.714          | -0.284 | 0.714      | REGRESSION |
```

The repo prints the standard error of each step (unpooled, from the two rates and run counts):

```
$ python3 evaluate.py --se
alpha-7b v2 delta +0.078 se 0.034 z +2.3
alpha-7b v3 delta -0.089 se 0.034 z -2.6
beta-13b v2 delta +0.000 se 0.033 z +0.0
beta-13b v3 delta -0.284 se 0.034 z -8.3
gamma-70b v2 delta +0.031 se 0.029 z +1.1
gamma-70b v3 delta -0.029 se 0.029 z -1.0
```

- `beta-13b v3`: z -8.3 in `python3 evaluate.py --se`. Hold. The drop is far outside sampling noise.
- `alpha-7b v3`: z -2.6 in `python3 evaluate.py --se`, past the 2.0 multiple, so it reads `REGRESSION`. Hold, then read the table: `v3` is near `v1`, and the flag comes from `v2` being high. The review question is whether `v2` was a good run.
- `gamma-70b v3`: z -1.0 in `python3 evaluate.py --se`, flag `ok`. Promote. It is a drop, and a drop under 0.05 is not flagged.

The query tells the owner which versions to look at. It does not tell the owner why.
