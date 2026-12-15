import io
import pathlib
import subprocess
import sys

root = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(root))
import evaluate
import warehouse


def cli(*args):
    return subprocess.run([sys.executable, "evaluate.py", *args], cwd=root, capture_output=True, text=True)


def conn_with(rows):
    conn = warehouse.connect()
    warehouse.load(conn, rows)
    return conn


def rows_for(version, passes, runs=20, model="m"):
    return [(model, version, f"c-{i}", "math", int(i < passes), 100, 10, "2026-06-01") for i in range(runs)]


def test_gate_exits_1_on_seeded_data_and_says_how_many():
    p = cli("--gate")
    assert p.returncode == 1
    assert p.stdout.startswith(evaluate.report())
    assert p.stdout.splitlines()[-1] == "gate: FAIL, 2 REGRESSION, 0 DRIFT, 0 INCONCLUSIVE rows"


def test_default_run_is_unchanged_and_exits_0():
    p = cli()
    assert p.returncode == 0 and p.stdout == evaluate.report()


def test_gate_exits_0_when_no_row_regresses():
    out = io.StringIO()
    code = evaluate.gate(conn_with(rows_for("v1", 10) + rows_for("v2", 10)), out)
    assert code == 0 and out.getvalue() == "gate: PASS, 0 REGRESSION, 0 DRIFT, 0 INCONCLUSIVE rows\n"


def test_gate_exits_1_on_one_regression_row():
    out = io.StringIO()
    code = evaluate.gate(conn_with(rows_for("v1", 80, 100) + rows_for("v2", 50, 100)), out)
    assert code == 1 and out.getvalue() == "gate: FAIL, 1 REGRESSION, 0 DRIFT, 0 INCONCLUSIVE rows\n"


def test_gate_refuses_an_empty_table():
    out = io.StringIO()
    assert evaluate.gate(warehouse.connect(), out) == 2
    assert "no rows" in out.getvalue()
