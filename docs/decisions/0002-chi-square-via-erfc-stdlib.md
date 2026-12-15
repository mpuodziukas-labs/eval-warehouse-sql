# 0002: the sample ratio p-value is a stdlib erfc formula, not a stats library

Status: accepted (2026-12-15)

## Context

`sample_ratio` needs a p-value for a chi-square goodness-of-fit test on a two-arm split. The repo's stated
contract is Python standard library only, no network, and a README block that is byte-equal to the evaluator
output on any machine.

## Decision

With two arms the test has one degree of freedom, so P(X >= x) = erfc(sqrt(x / 2)). `analyst.chi2_p`
implements exactly that with `math.erfc` and is registered as a deterministic SQL function in
`warehouse.py`, so the query stays a single SQL statement.

## Alternatives considered

- scipy `chi2.sf` or `chisquare`: correct and general, but it adds a dependency that has to be
  hash-locked, and its float output can differ in the last digit across versions, which would make the
  README equality test flaky. Lost on the stdlib-only contract.
- A hand-rolled series or table lookup for the chi-square tail: more code, more places to be wrong.
  Lost because `erfc` is exact for one degree of freedom.
- Computing the statistic in SQL and the p-value in a notebook: splits the check across two places and the
  `SRM` flag could no longer be asserted by the test suite alone. Lost.

## Consequences

- The formula is only valid for exactly two arms. A three-arm experiment needs a different tail function;
  nothing in the code guards against passing one.
- `test_chi2_p_matches_erfc_formula` pins the function, and the mutant "expected split changed" in
  `mutants.json` proves the query reacts when the planned 50/50 is altered.
- The 0.001 threshold is fixed in the query. It is chosen to keep false alarms rare on a check that runs
  per experiment, at the cost of missing small real skews on small samples.
