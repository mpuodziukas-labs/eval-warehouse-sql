import pathlib
import sqlite3
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import warehouse

# Hand-built fixture: (model, prompt_version, case_id, category, passed, latency_ms, tokens, run_date)
FIXTURE = [
    ("m1", "v1", "c1", "math", 1, 100, 10, "2026-06-01"),
    ("m1", "v1", "c2", "math", 1, 200, 10, "2026-06-02"),
    ("m1", "v1", "c3", "code", 1, 300, 10, "2026-06-03"),
    ("m1", "v1", "c4", "code", 0, 400, 10, "2026-06-08"),
    ("m1", "v2", "c1", "math", 1, 110, 10, "2026-06-08"),
    ("m1", "v2", "c2", "math", 0, 210, 10, "2026-06-09"),
    ("m1", "v2", "c3", "code", 0, 310, 10, "2026-06-09"),
    ("m1", "v2", "c4", "code", 0, 410, 10, "2026-06-10"),
    ("m2", "v1", "c1", "math", 1, 50, 5, "2026-06-01"),
    ("m2", "v1", "c2", "math", 1, 60, 5, "2026-06-02"),
    ("m2", "v2", "c1", "math", 1, 55, 5, "2026-06-08"),
    ("m2", "v2", "c2", "math", 1, 65, 5, "2026-06-15"),
    ("m1", "v1", "c4", "code", 1, 420, 10, "2026-06-15"),
    ("m2", "v2", "c1", "math", 1, 57, 5, "2026-06-15"),
]


@pytest.fixture
def db():
    conn = warehouse.connect()
    warehouse.load(conn, FIXTURE)
    return conn


def run(db, name):
    return db.execute(warehouse.queries()[name]["sql"]).fetchall()


# covers: R2
def test_all_queries_present_and_documented():
    qs = warehouse.queries()
    assert list(qs) == [
        "pass_rate_regression",
        "worst_categories",
        "latency_p95",
        "flaky_cases",
        "weekly_trend",
        "simpson_reversal",
        "sample_ratio",
        "join_fanout",
        "judge_corrected",
    ]
    assert all(q["question"] for q in qs.values())


# covers: R3
def test_pass_rate_regression(db):
    assert run(db, "pass_rate_regression") == [
        ("m1", "v1", 5, 0.8, None, None, None, "baseline"),
        ("m1", "v2", 4, 0.25, 0.8, -0.55, 0.8, "INCONCLUSIVE"),
        ("m2", "v1", 2, 1.0, None, None, None, "baseline"),
        ("m2", "v2", 3, 1.0, 1.0, 0.0, 1.0, "ok"),
    ]


# covers: R3
def test_worst_categories(db):
    assert run(db, "worst_categories") == [("code", 5, 0.4), ("math", 9, 0.889)]


# covers: R3
def test_latency_p95(db):
    assert run(db, "latency_p95") == [("m1", 9, 420), ("m2", 5, 65)]


# covers: R3
def test_flaky_cases(db):
    assert run(db, "flaky_cases") == [("m1", "v1", "c4", 2, 1)]


# covers: R3
def test_weekly_trend(db):
    assert run(db, "weekly_trend") == [
        ("2026-W22", 5, 1.0, None),
        ("2026-W23", 6, 0.333, -0.667),
        ("2026-W24", 3, 1.0, 0.667),
    ]


# covers: R5
def test_schema_rejects_duplicate_run_and_bad_passed(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO eval_results(model,prompt_version,case_id,category,passed,latency_ms,tokens,run_date) "
                   "VALUES ('m1','v1','c1','math',1,1,1,'2026-06-01')")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO eval_results(model,prompt_version,case_id,category,passed,latency_ms,tokens,run_date) "
                   "VALUES ('m9','v1','c1','math',2,1,1,'2026-06-01')")


# covers: R5
def test_indexes_exist(db):
    names = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='index'")}
    assert {"idx_model_version", "idx_category", "idx_run_date"} <= names


# covers: R6
def test_mutant_regression_flag_depends_on_drop():
    # Mutant: a query that never flags must differ from the real one on a clear drop (80 to 60 of 100).
    conn = warehouse.connect()
    warehouse.load(conn, [("m", v, f"c-{i}", "math", int(i < p), 100, 10, "2026-06-01")
                          for v, p in (("v1", 80), ("v2", 60)) for i in range(100)])
    sql = warehouse.queries()["pass_rate_regression"]["sql"].replace("'REGRESSION'", "'ok'")
    assert conn.execute(sql).fetchall() != run(conn, "pass_rate_regression")


# covers: R7
def test_generator_is_seeded_and_sized():
    a = warehouse.generate_rows(seed=7)
    assert a == warehouse.generate_rows(seed=7)
    assert a != warehouse.generate_rows(seed=8)
    assert 2000 <= len(a) <= 5000
    conn = warehouse.connect()
    warehouse.load(conn, a)
    assert conn.execute("SELECT COUNT(*) FROM eval_results").fetchone()[0] == len(a)


def test_regression_previous_version_sorts_numerically(db):
    # text order would put v10 first, so v2 would compare with v10 and v10 would read as the baseline
    conn = warehouse.connect()
    rows = []
    for version, passes in (("v2", 80), ("v9", 80), ("v10", 50)):
        rows += [("m", version, f"c-{i}", "math", int(i < passes), 100, 10, "2026-06-01") for i in range(100)]
    warehouse.load(conn, rows)
    got = [(r[1], r[-1]) for r in run(conn, "pass_rate_regression")]
    assert got == [("v2", "baseline"), ("v9", "ok"), ("v10", "REGRESSION")]
