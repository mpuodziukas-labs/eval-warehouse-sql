# Decision memo: hold or promote a prompt version

All data in this repo is synthetic. This memo describes the decision the query is built to support. No deployment exists.

## Limits

- Nothing enforces the hold. `python3 evaluate.py` exits 0 even when it prints `REGRESSION`. `make gate` exits 1, but only a pipeline that runs it can block a promotion; the repo does not wire it into one.
- Each version is compared with the previous one only. A slow slide of under 0.05 per step is not flagged (`docs/risk-brief.md`, false pass).
- No significance test. A 10-run sample can flag a one-run change (`docs/risk-brief.md`, false fail).
- Synthetic data: the numbers show the queries work, not how any real model behaves.

## Decision

Whether a model and prompt version may be promoted past its previous version, or is held for review.

## Owner role

Eval owner: the role that accepts or rejects a prompt-version change.

## Threshold

A version is flagged `REGRESSION` when its pass rate is 0.05 or more below the previous version of the same model (`queries/01_pass_rate_regression.sql`, `rate - prev_rate <= -0.05`). The first version of a model is `baseline`.

The four analyst checks add their own stop signs before a number is read:

- `simpson_reversal` flag 1: do not read the overall rate.
- `sample_ratio` flag `SRM` (p < 0.001): do not read the experiment.
- `join_fanout` guard `FANOUT`: do not read the joined rate.
- `judge_corrected` status `REFUSED`: do not use the corrected rate (`python3 analyst.py judge` exits 1).

## Action on breach

1. Run `make gate`. It prints the report and exits 1 when any row reads `REGRESSION` (last line `gate: FAIL, 2 REGRESSION rows` on the seeded data). Exit 0 means no row was flagged.
2. Hold the flagged version. Do not promote it.
3. Read `flaky_cases` and `worst_categories` in the same report to see where the drop sits.
4. Re-run on a larger sample before reversing the hold, because the threshold is not significance-tested.

## Evidence command

```
python3 evaluate.py
```

It prints nine tables. On the seeded data it flags `alpha-7b v3` (delta -0.089) and `beta-13b v3` (delta -0.284) and leaves `gamma-70b v3` (delta -0.029) at `ok`. For a CSV of your own rows: `python3 triage.py validate <file> --out results.csv`, then `python3 triage.py regress <file>`.
