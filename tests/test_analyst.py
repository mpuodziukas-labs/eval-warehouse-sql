import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import analyst
import warehouse


def planted_db():
    conn = warehouse.connect()
    warehouse.load_planted(conn)
    return conn


def run(conn, name):
    return conn.execute(warehouse.queries()[name]["sql"]).fetchall()


# A1: Simpson reversal. Planted counts (runs, passes):
#   easy: A 100/90 = 0.900, B 800/640 = 0.800   hard: A 800/240 = 0.300, B 100/20 = 0.200
#   overall: A 330/900 = 0.367, B 660/900 = 0.733, so B wins overall and loses in both categories.
# Control: B wins in both categories, so no reversal.
def test_simpson_reversal_flag_on_planted_not_on_control():
    rows = run(planted_db(), "simpson_reversal")
    flags = {r[0]: r[5] for r in rows if r[1] == "overall"}
    assert flags == {"control": 0, "planted": 1}


def test_simpson_reversal_rates():
    rows = run(planted_db(), "simpson_reversal")
    planted = {r[1]: (round(r[2], 3), round(r[3], 3)) for r in rows if r[0] == "planted"}
    assert planted == {"overall": (0.367, 0.733), "easy": (0.9, 0.8), "hard": (0.3, 0.2)}


# A2: sample ratio mismatch, planned split 50/50, chi-square with 1 degree of freedom.
# p = erfc(sqrt(x / 2)) because the survival function of chi-square(1) is erfc(sqrt(x / 2)).
# Skewed arm counts 5500/4500: expected 5000 each, x = 500^2/5000 + 500^2/5000 = 50 + 50 = 100,
#   p = erfc(sqrt(50)) = erfc(7.071) = about 1.5e-23, far below 0.001, so it is flagged.
# Even-ish arm counts 5040/4960: x = 40^2/5000 + 40^2/5000 = 0.32 + 0.32 = 0.64,
#   p = erfc(sqrt(0.32)) = erfc(0.5657) = 1 - erf(0.5657) = 1 - 0.5763 = about 0.4237, not flagged.
def test_sample_ratio_flags_skew_not_control():
    rows = {r[0]: r for r in run(planted_db(), "sample_ratio")}
    skew, even = rows["skewed_5500_4500"], rows["even_5040_4960"]
    assert skew[1:4] == (5500, 4500, 100.0)
    assert skew[4] < 0.001 and skew[5] == "SRM"
    assert even[1:4] == (5040, 4960, 0.64)
    assert abs(even[4] - 0.4237) < 0.0005 and even[5] == "ok"


def test_chi2_p_matches_erfc_formula():
    import math
    assert analyst.chi2_p(0.64) == math.erfc(math.sqrt(0.32))


# A3: join fan-out. 100 runs, 60 pass. Each passing run has 3 annotations, each failing run has 1.
# True pass rate = 60 / 100 = 0.6. Joining runs to annotations row by row gives 60 * 3 = 180 passing rows
# out of 180 + 40 = 220 rows, so the metric reads 180 / 220 = 0.818. Pre-aggregating annotations to one
# row per run before the join keeps 100 rows and the rate stays 0.6.
def test_join_fanout_guard_flags_fanout_passes_preaggregated():
    conn = planted_db()
    rows = {r[0]: r for r in run(conn, "join_fanout")}
    assert rows["fanout_join"][1:] == (100, 220, 0.818, "FANOUT")
    assert rows["preaggregated_join"][1:] == (100, 100, 0.6, "ok")
    true_rate = conn.execute("SELECT 1.0 * SUM(passed) / COUNT(*) FROM fanout_runs").fetchone()[0]
    assert true_rate == 0.6
    assert rows["no_join"][3] == round(true_rate, 3) == rows["preaggregated_join"][3]


# A4: judge correction (Rogan and Gladen 1978). Calibration: 100 human-positive items, judge passes 72
# (sensitivity 0.72); 100 human-negative items, judge passes 18 (specificity 1 - 0.18 = 0.82).
# Scored set by construction: 1000 items, 200 truly pass (true rate 0.2). Judge passes 140 of the 200
# and 160 of the 800, so the raw judge rate is 300 / 1000 = 0.30.
# corrected = (observed + spec - 1) / (sens + spec - 1) = (0.30 + 0.82 - 1) / (0.72 + 0.82 - 1)
#           = 0.12 / 0.54 = 0.2222, closer to 0.2 than 0.30 is.
def test_judge_corrected_is_closer_to_truth_than_raw():
    conn = planted_db()
    (n_pos, n_neg, sens, spec, observed, corrected, status), = run(conn, "judge_corrected")
    assert (n_pos, n_neg, sens, spec, observed, status) == (100, 100, 0.72, 0.82, 0.3, "ok")
    assert corrected == round(0.12 / 0.54, 3)
    true_rate = conn.execute("SELECT 1.0 * SUM(true_label) / COUNT(*) FROM judge_scored").fetchone()[0]
    assert true_rate == 0.2
    assert abs(corrected - true_rate) < abs(observed - true_rate)


def _calibration_conn(pos_rows, neg_rows, pos_judge_pass, neg_judge_pass):
    conn = warehouse.connect()
    conn.executemany("INSERT INTO judge_calibration VALUES (?,?,?)",
                     [(i, 1, int(i < pos_judge_pass)) for i in range(pos_rows)]
                     + [(1000 + i, 0, int(i < neg_judge_pass)) for i in range(neg_rows)])
    conn.executemany("INSERT INTO judge_scored VALUES (?,?,?)", [(i, i % 2, i % 2) for i in range(100)])
    return conn


def test_judge_refuses_small_calibration_with_exit_1_and_reason():
    import io
    out = io.StringIO()
    assert analyst.judge_exit(_calibration_conn(49, 100, 45, 10), out) == 1
    assert "REFUSED: fewer than 50 calibration rows in a class" in out.getvalue()


def test_judge_refuses_uninformative_judge_with_exit_1_and_reason():
    import io
    out = io.StringIO()
    # sensitivity 0.5, specificity 0.5, so sens + spec - 1 = 0 <= 0.05
    assert analyst.judge_exit(_calibration_conn(100, 100, 50, 50), out) == 1
    assert "REFUSED: sensitivity + specificity - 1 <= 0.05" in out.getvalue()


def test_judge_cli_exit_0_on_planted_data():
    import subprocess
    root = pathlib.Path(__file__).parent.parent
    p = subprocess.run([sys.executable, "analyst.py", "judge"], cwd=root, capture_output=True, text=True)
    assert p.returncode == 0 and "ok" in p.stdout


def test_judge_corrected_is_clipped_to_unit_interval():
    conn = _calibration_conn(100, 100, 80, 10)  # sens 0.8, spec 0.9, scored half pass (true and judge)
    conn.execute("UPDATE judge_scored SET judge_label = 0")  # observed 0 -> (0 + 0.9 - 1) / 0.7 < 0
    (_, _, _, _, observed, corrected, status), = conn.execute(warehouse.queries()["judge_corrected"]["sql"]).fetchall()
    assert (observed, corrected, status) == (0.0, 0.0, "ok")
