import io
import pathlib
import sys

root = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(root))
import evaluate
import warehouse


def rows_for(version, passes, runs, model="m"):
    return [(model, version, f"c-{i}", "math", int(i < passes), 100, 10, "2026-06-01") for i in range(runs)]


def flags(*steps, model="m"):
    """steps: (version, passes, runs). Returns the flag column in version order."""
    conn = warehouse.connect()
    warehouse.load(conn, [r for v, p, n in steps for r in rows_for(v, p, n, model)])
    return [r[-1] for r in conn.execute(warehouse.queries()["pass_rate_regression"]["sql"])]


def gate_of(*steps):
    conn = warehouse.connect()
    warehouse.load(conn, [r for v, p, n in steps for r in rows_for(v, p, n)])
    out = io.StringIO()
    return evaluate.gate(conn, out), out.getvalue()


SLIDE = (("v1", 240, 300), ("v2", 228, 300), ("v3", 216, 300), ("v4", 204, 300))   # 0.80 0.76 0.72 0.68


def test_slow_slide_of_small_steps_is_flagged_as_drift():
    assert flags(*SLIDE) == ["baseline", "ok", "DRIFT", "DRIFT"]


def test_drift_below_two_standard_errors_is_inconclusive():
    assert flags(("v1", 80, 100), ("v2", 76, 100), ("v3", 72, 100)) == ["baseline", "ok", "INCONCLUSIVE"]


def test_step_drop_beyond_two_standard_errors_is_regression():
    assert flags(("v1", 80, 100), ("v2", 60, 100)) == ["baseline", "REGRESSION"]


def test_step_drop_within_two_standard_errors_is_inconclusive():
    assert flags(("v1", 16, 20), ("v2", 15, 20)) == ["baseline", "INCONCLUSIVE"]


def test_small_drop_stays_ok_however_certain():
    assert flags(("v1", 8000, 10000), ("v2", 7600, 10000)) == ["baseline", "ok"]


def test_gate_exits_1_on_drift():
    code, line = gate_of(*SLIDE)
    assert code == 1 and line == "gate: FAIL, 0 REGRESSION, 2 DRIFT, 0 INCONCLUSIVE rows\n"


def test_gate_exits_3_when_only_inconclusive():
    code, line = gate_of(("v1", 16, 20), ("v2", 15, 20))
    assert code == 3 and line == "gate: INCONCLUSIVE, 0 REGRESSION, 0 DRIFT, 1 INCONCLUSIVE rows\n"


def test_gate_regression_outranks_inconclusive():
    conn = warehouse.connect()
    warehouse.load(conn, rows_for("v1", 80, 100, "a") + rows_for("v2", 60, 100, "a")
                   + rows_for("v1", 16, 20, "b") + rows_for("v2", 15, 20, "b"))
    out = io.StringIO()
    assert evaluate.gate(conn, out) == 1
