import math
import pathlib
import subprocess
import sys

root = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(root))
import analyst


def test_diff_se_matches_the_formula():
    assert analyst.diff_se(0.7, 100, 0.5, 100) == math.sqrt(0.7 * 0.3 / 100 + 0.5 * 0.5 / 100)


def test_diff_se_is_zero_when_both_rates_are_certain():
    assert analyst.diff_se(1.0, 50, 1.0, 50) == 0.0


def test_se_command_prints_delta_se_and_z_per_version_step():
    p = subprocess.run([sys.executable, "evaluate.py", "--se"], cwd=root, capture_output=True, text=True)
    assert p.returncode == 0
    lines = p.stdout.splitlines()
    assert "beta-13b v3 delta -0.284 se 0.034 z -8.3" in lines
    assert "alpha-7b v3 delta -0.089 se 0.034 z -2.6" in lines
    assert not any(" v1 " in ln for ln in lines if ln.startswith(("alpha", "beta", "gamma")))


def test_se_lines_order_versions_by_number():
    import evaluate
    import warehouse
    conn = warehouse.connect()
    rows = []
    for version, passes in (("v10", 5), ("v2", 8), ("v9", 8)):
        rows += [("m", version, f"c-{i}", "math", int(i < passes), 100, 10, "2026-06-01") for i in range(10)]
    warehouse.load(conn, rows)
    assert [ln.split()[1] for ln in evaluate.se_lines(conn)] == ["v9", "v10"]
