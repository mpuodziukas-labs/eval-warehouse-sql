# Controls

This is a control template, not an operating control. Each row names a NIST control this repo supports and the command that shows it. "Supports" means the repo is evidence toward the control. It does not mean that any system has put the control in place or that the control works there.

<!-- controls:begin sha=8cbd389b -->
| framework | control | control title | what this repo does | proving command |
|---|---|---|---|---|
| NIST AI RMF 1.0 | MEASURE 2.3 | AI systems evaluated for trustworthy characteristics | Flags a model version whose pass rate fell against the previous version | `python3 -m pytest -q tests/test_queries.py::test_pass_rate_regression` |
| NIST SP 800-53 Rev 5 | SI-10 | Information Input Validation | Rejects duplicate runs and out-of-range pass values at load | `python3 -m pytest -q tests/test_queries.py::test_schema_rejects_duplicate_run_and_bad_passed` |
| NIST SP 800-53 Rev 5 | SA-11 | Developer Testing and Evaluation | Runs the unit suite over the seeded eval warehouse | `make test` |
| NIST SSDF (SP 800-218) | PW.8 | Test Executable Code to Identify Vulnerabilities | Tests the queries against seeded data with planted regressions | `make test` |
<!-- controls:end -->

The OSCAL file [controls/assessment-results.json](controls/assessment-results.json) also holds the 3 SP 800-53 and AI RMF rows. The receipts-to-oscal tool wrote it in OSCAL 1.1.x from one run of each command. It leaves out the CSF 2.0, SSDF and AI 600-1 rows, because the tool reads only SP 800-53 and AI RMF ids. A script writes this page. To change it, edit the row source and rebuild.
