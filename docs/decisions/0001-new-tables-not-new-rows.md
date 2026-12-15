# 0001: planted cases live in new tables, not new rows

Status: accepted (2026-12-15)

Context: the four analyst checks need planted cases (a reversal, a skewed split, a fan-out, a biased judge).

Decision: each planted case gets its own table in `schema.sql`. No row is added to `eval_results`.

Why: the first five query outputs and the README block for them stay byte-identical, so an old result can
still be reproduced and compared. A planted case in the main table would shift every old rate.

Cost: more schema (six extra tables) and one extra loader, `load_planted`, that a reader has to find.
