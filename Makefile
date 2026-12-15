PYTHON ?= python3
TEST_CMD ?= $(PYTHON) -m pytest -q -p no:cacheprovider tests
# RESULTS_CMD prints the README results table; set it to the repo's own generator
RESULTS_CMD ?= $(PYTHON) tools/results_block.py

.PHONY: help test selftest mutants regen check gate triage false-pass false-fail

help:
	@printf '%s\n' \
	  'help     show this help' \
	  'test     run unit tests' \
	  'selftest run the planted-fault mutants (alias of mutants)' \
	  'mutants  run mutation tests' \
	  'regen    regenerate README results table' \
	  'check    fail if README results table is stale' \
	  'gate     run the report, exit 1 if any row reads REGRESSION' \
	  'triage   check the messy table, write examples/results.csv (exits 1: 4 planted faults)' \
	  'false-pass run the regression query on an input it wrongly accepts' \
	  'false-fail run the regression query on an input it wrongly flags'

test:
	$(TEST_CMD)

selftest: mutants

mutants:
	$(PYTHON) tools/mutants.py --cmd "$(TEST_CMD)"

regen:
	$(PYTHON) tools/regen_table.py --cmd "$(RESULTS_CMD)"

check:
	$(PYTHON) tools/regen_table.py --check --cmd "$(RESULTS_CMD)"

triage:
	$(PYTHON) triage.py validate examples/messy_eval_results.csv --out examples/results.csv

false-pass:
	$(PYTHON) triage.py regress examples/false_pass.csv

false-fail:
	$(PYTHON) triage.py regress examples/false_fail.csv

gate:
	$(PYTHON) evaluate.py --gate
