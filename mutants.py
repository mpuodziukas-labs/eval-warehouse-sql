"""Mutation check: flip each decision in a scratch copy, the matching tests must go RED.
A control copy must pass first. A mutant that hangs past TIMEOUT counts as killed.
Usage: python3 mutants.py [repo_dir]   (default: the directory holding this file)"""
import pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent
TIMEOUT = 120                                           # seconds per test run
TQ = "tests/test_queries.py"
TR = "tests/test_readme.py"
W = "warehouse.py"
SCH = "schema.sql"
Q1 = "queries/01_pass_rate_regression.sql"
Q2 = "queries/02_worst_categories.sql"
Q3 = "queries/03_latency_p95.sql"
Q4 = "queries/04_flaky_cases.sql"
Q5 = "queries/05_weekly_trend.sql"
# (name, file, text to remove, text to put in, test file that must fail)
MUTANTS = [
    ("regression: the threshold is 60 points", Q1, "WHEN rate - prev_rate <= -0.05 THEN 'REGRESSION'", "WHEN rate - prev_rate <= -0.6 THEN 'REGRESSION'", TQ),
    ("regression: the previous version spans all models", Q1, "LAG(rate) OVER (PARTITION BY model ORDER BY prompt_version)", "LAG(rate) OVER (ORDER BY prompt_version)", TQ),
    ("regression: the first version is not a baseline", Q1, "WHEN prev_rate IS NULL THEN 'baseline'", "WHEN prev_rate IS NULL THEN 'ok'", TQ),
    ("regression: the pass rate is halved", Q1, "1.0 * SUM(passed) / COUNT(*) AS rate", "1.0 * SUM(passed) / COUNT(*) / 2 AS rate", TQ),
    ("worst: the best category comes first", Q2, "ORDER BY pass_rate ASC, category", "ORDER BY pass_rate DESC, category", TQ),
    ("worst: only one category is listed", Q2, "LIMIT 5;", "LIMIT 1;", TQ),
    ("p95: the nearest rank rounds down", Q3, "WHERE rn = (n * 95 + 99) / 100", "WHERE rn = (n * 95) / 100", TQ),
    ("p95: the slowest model is last", Q3, "ORDER BY p95_ms DESC, model;", "ORDER BY p95_ms ASC, model;", TQ),
    ("flaky: always-pass cases are listed", Q4, "HAVING SUM(passed) > 0 AND SUM(passed) < COUNT(*)", "HAVING SUM(passed) > 0", TQ),
    ("flaky: nothing is listed", Q4, "LIMIT 10;", "LIMIT 0;", TQ),
    ("weekly: the week label drops its W", Q5, "strftime('%Y-W%W', run_date)", "strftime('%Y-%W', run_date)", TQ),
    ("weekly: the delta runs backwards", Q5, "ROUND(rate - LAG(rate) OVER (ORDER BY week), 3)", "ROUND(LAG(rate) OVER (ORDER BY week) - rate, 3)", TQ),
    ("weekly: the newest week is first", Q5, "ORDER BY week;", "ORDER BY week DESC;", TQ),
    ("schema: a pass flag of 2 is accepted", SCH, "CHECK (passed IN (0, 1))", "CHECK (passed IN (0, 1, 2))", TQ),
    ("schema: a duplicate run is accepted", SCH, "UNIQUE (model, prompt_version, case_id, run_date)", "UNIQUE (model, prompt_version, case_id, run_date, id)", TQ),
    ("schema: the run_date index is misnamed", SCH, "CREATE INDEX idx_run_date ", "CREATE INDEX idx_run_datex ", TQ),
    ("loader: queries load newest file first", W, 'sorted((ROOT / "queries").glob("*.sql"))', 'sorted((ROOT / "queries").glob("*.sql"), reverse=True)', TQ),
    ("generator: hard cases are harder", W, "hard = (c % 4) * 0.04", "hard = (c % 4) * 0.05", TR),
    ("generator: the start date moves a week", W, "datetime.date(2026, 6, 1)", "datetime.date(2026, 6, 8)", TR),
    ("generator: nine runs per case", W, "RUNS_PER_CASE = 8", "RUNS_PER_CASE = 9", TR),
    ("generator: case ids use four letters", W, "{category[:3]}", "{category[:4]}", TR),
    ("generator: beta v3 regresses less", W, '("beta-13b", "v3"): -0.28', '("beta-13b", "v3"): -0.2', TR),
    ("render: a missing value prints empty", W, '"-" if v is None', '"" if v is None', TR),
    ("render: floats print two decimals", W, 'f"{v:.3f}"', 'f"{v:.2f}"', TR),
]


def pytest_rc(tree, test):
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test],
                           cwd=tree, capture_output=True, timeout=TIMEOUT,
                           env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    except subprocess.TimeoutExpired:
        return 124                                      # a mutant that hangs the tests is caught
    return r.returncode


def fresh(tmp, name):
    dst = pathlib.Path(tmp) / name
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
    return dst


def main():
    killed = 0
    tests = sorted({m[4] for m in MUTANTS})
    with tempfile.TemporaryDirectory() as tmp:
        for t in tests:
            if pytest_rc(fresh(tmp, "control-" + pathlib.Path(t).stem), t) != 0:
                print(f"control FAIL {t}"); return 1
        print(f"control {len(tests)}/{len(tests)} test files pass unmodified")
        for i, (name, f, old, new, test) in enumerate(MUTANTS):
            tree = fresh(tmp, f"m{i}")
            src = (tree / f).read_text()
            if src.count(old) != 1:
                print(f"mutant {name}: pattern matched {src.count(old)} times, want 1"); return 1
            (tree / f).write_text(src.replace(old, new, 1))
            red = pytest_rc(tree, test) != 0
            killed += red
            print(f"{'RED ' if red else 'LIVE'} {name}")
    print(f"mutants killed {killed}/{len(MUTANTS)}")
    return 0 if killed == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
