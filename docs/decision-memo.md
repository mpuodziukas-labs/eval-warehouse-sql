# Decision memo: hold or promote a prompt version

All data in this repo is synthetic. This memo describes the decision the query is built to support. No deployment exists.

## Limits

- Nothing enforces the hold by itself. `python3 evaluate.py` exits 0 even when it prints `REGRESSION`. `make gate` exits 1, and CI runs it on the seeded data, but the repo wires it into no release pipeline.
- A change in item mix is invisible. The rule reads the overall pass rate only, so a category can fall while the total rises, and a mix shift can read as a regression (`docs/risk-brief.md`, false pass and false fail; reproduce with `make false-pass` and `make false-fail`).
- The standard-error multiple is a fixed choice, not a derived one. Small samples return `INCONCLUSIVE`, which holds the change until a larger run exists.
- Synthetic data: the numbers show the queries work, not how any real model behaves.

## Decision

Whether a model and prompt version may be promoted past its earlier versions, or is held for review.

### A drop must clear two tests before it counts

A drop of 0.05 or more counts only if it is also at least 2 standard errors. A small sample that fails the second test reads `INCONCLUSIVE` and holds the change until a larger run exists.
`python3 evaluate.py --se` prints `alpha-7b v3 delta -0.089 se 0.034 z -2.6`.

### The gate reports the hold and does not enforce it

`make gate` exits 1 when a row reads `REGRESSION` or `DRIFT`, but `python3 evaluate.py` exits 0 even then, and the repo wires the gate into no release pipeline.
The last line of `make gate` on the seeded data is `gate: FAIL, 2 REGRESSION, 0 DRIFT, 0 INCONCLUSIVE rows`.

### The rule reads the overall rate and not the item mix

A category can fall while the total rises, and a mix shift can read as a regression, so a person checks the per-category rates before reversing a hold, as [the risk brief](risk-brief.md) reproduces.
`make false-pass` prints `delta-3b` with flag `ok`; `make false-fail` prints `echo-3b` with delta -0.300 and flag `REGRESSION`.

## Owner role

Eval owner: the role that accepts or rejects a prompt-version change.

## Threshold

Two drops are tested in `queries/01_pass_rate_regression.sql`. Run `python3 evaluate.py` to print the flags.

- Step: pass rate is 0.05 or more below the previous version of the same model.
- Drift: pass rate is 0.05 or more below the best earlier version of the same model (the slow slide).

A drop counts only if it is also at least 2 standard errors (`diff_se`; `python3 evaluate.py --se` prints it for each step). A step that clears both tests reads `REGRESSION`, a drift that clears both reads `DRIFT`, and a drop that clears the 0.05 test but not the standard-error test reads `INCONCLUSIVE`. The first version of a model is `baseline`.

The four analyst checks add their own stop signs before a number is read:

- `simpson_reversal` flag 1: do not read the overall rate.
- `sample_ratio` flag `SRM` (p < 0.001): do not read the experiment.
- `join_fanout` guard `FANOUT`: do not read the joined rate.
- `judge_corrected` status `REFUSED`: do not use the corrected rate (`python3 analyst.py judge` exits 1).

## Action on breach

Exit code policy of `make gate` (the script exit is shown; `make` itself prints `Error` and returns 2 for any nonzero script exit):

| script exit | meaning | action |
|---|---|---|
| 1 | any row reads `REGRESSION` or `DRIFT` | hold the version |
| 3 | no such row, at least one reads `INCONCLUSIVE` | hold until a larger sample is run |
| 2 | no rows to check | fix the input |
| 0 | every row is `baseline` or `ok` | promote |

1. Run `make gate`. The last line on the seeded data is `gate: FAIL, 2 REGRESSION, 0 DRIFT, 0 INCONCLUSIVE rows`.
2. Hold the flagged version. Do not promote it.
3. Read `flaky_cases` and `worst_categories` in the same report to see where the drop sits.
4. Check the per-category rates before reversing the hold, because the rule does not read item mix: `python3 triage.py regress <file>` prints them.

## Evidence command

```
python3 evaluate.py
```

It prints nine tables. On the seeded data it flags `alpha-7b v3` and `beta-13b v3` as `REGRESSION` and leaves `gamma-70b v3` at `ok`. For a CSV of your own rows: `python3 triage.py validate <file> --out results.csv`, then `python3 triage.py regress <file>`.
