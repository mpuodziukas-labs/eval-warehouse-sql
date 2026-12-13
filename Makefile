PYTHON ?= python3
TEST_CMD ?= $(PYTHON) -m pytest -q -p no:cacheprovider tests
# RESULTS_CMD prints the README results table; set it to the repo's own generator
RESULTS_CMD ?= $(PYTHON) tools/results_block.py

.PHONY: help test mutants regen check

help:
	@printf '%s\n' \
	  'help     show this help' \
	  'test     run unit tests' \
	  'mutants  run mutation tests' \
	  'regen    regenerate README results table' \
	  'check    fail if README results table is stale'

test:
	$(TEST_CMD)

mutants:
	$(PYTHON) tools/mutants.py --cmd "$(TEST_CMD)"

regen:
	$(PYTHON) tools/regen_table.py --cmd "$(RESULTS_CMD)"

check:
	$(PYTHON) tools/regen_table.py --check --cmd "$(RESULTS_CMD)"
