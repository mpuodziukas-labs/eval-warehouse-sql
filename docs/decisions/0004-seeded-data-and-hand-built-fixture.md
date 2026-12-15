# 0004: synthetic data from a fixed seed, exact assertions on a 14-row fixture

Status: accepted (2026-12-15)

## Context

The queries must be shown correct, and the README must show results a reader can reproduce, without any real
model data and without a result that moves between runs.

## Decision

Two data sources with different jobs. `warehouse.generate_rows(seed=42)` builds the 3456-row warehouse used
for the README report, with a planted regression and planted flaky cases. `FIXTURE` in
`tests/test_queries.py` is 14 hand-written rows whose query results were worked out by hand and are asserted
exactly. The README block is compared to the live evaluator output by `test_readme_contains_exact_output`.

## Alternatives considered

- Assert against the 3456-row output only: a wrong query and a wrong expectation can agree, because the
  expected values came from the same code. Lost; the hand-built fixture is the independent check.
- Random data per run: output differs every time, so the README could not be checked for drift. Lost.
- A real public eval dataset: ties results to someone else's data and licence and invites claims about real
  models. Lost; the README honesty statement says nothing here describes a real model.

## Consequences

- The seeded numbers prove the queries run and flag a planted effect; they say nothing about real
  frequencies. The planted cases were written by the author.
- Any generator change shifts every README number, so the README block must be rebuilt by running `make regen`;
  `make check` fails until it is.
- The hand-built fixture is small, so it covers query logic but not scale behaviour (see Limitations).
