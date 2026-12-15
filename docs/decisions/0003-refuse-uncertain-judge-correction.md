# 0003: the judge correction refuses instead of printing a number it cannot defend

Status: accepted (2026-12-15)

## Context

An LLM judge has measured sensitivity and specificity on a human-labelled calibration table. The corrected
pass rate is (observed + specificity - 1) / (sensitivity + specificity - 1) (the Rogan-Gladen estimator).
That ratio is unstable when the judge is near chance, and the rates themselves are noisy when a calibration
class is small.

## Decision

`queries/09_judge_corrected.sql` emits status `REFUSED: ...` and a NULL corrected value when either
calibration class has fewer than 50 rows or when sensitivity + specificity - 1 is 0.05 or less.
`python3 analyst.py judge` turns any non-`ok` status into exit code 1 with the reason line. When the value is
emitted it is clipped to [0, 1].

## Alternatives considered

- Always print the corrected number with a warning column: a dashboard that reads only the number would
  show an unreliable value. Lost because a warning that can be ignored is not a gate.
- Report a confidence interval and let the reader decide: more honest, but it needs a bootstrap or delta
  method that is out of scope for a stdlib SQL demo. Lost on scope; it is listed as a limitation.
- Raise an error in SQL: SQLite has no way to abort a query with a message, so the refusal lives in the
  status column and the CLI. Lost for lack of mechanism.

## Consequences

- A refusal is a true non-answer: a legitimate but small calibration set produces exit 1 and no number.
- The two thresholds (50 rows, 0.05) are judgment values, not derived from a power calculation.
- Tests: `test_judge_refuses_small_calibration_with_exit_1_and_reason`,
  `test_judge_refuses_uninformative_judge_with_exit_1_and_reason`,
  `test_judge_corrected_is_clipped_to_unit_interval`; mutant "correction drops the minus one" covers the formula.
- The interval is still missing, so a returned `ok` value is a point estimate only.
