import csv
import pathlib
import subprocess
import sys

root = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(root))
import triage
import warehouse

HEADER = "model,prompt_version,case_id,category,passed,latency_ms,tokens,run_date\n"


def cli(*args):
    return subprocess.run([sys.executable, "triage.py", *args], cwd=root, capture_output=True, text=True)


def test_messy_table_has_exactly_the_four_planted_faults():
    rows = triage.read_rows(root / "examples" / "messy_eval_results.csv")
    faults = triage.validate(rows)
    assert [(f["row"], f["fault"], f["column"]) for f in faults] == [
        (4, "DUPLICATE_KEY", "model,prompt_version,case_id,run_date"),
        (7, "NULL_REQUIRED", "category"),
        (9, "OUT_OF_RANGE", "passed"),
        (11, "WRONG_TYPE", "tokens"),
    ]


def test_validate_cli_exits_1_names_all_faults_and_writes_results_csv(tmp_path):
    out = tmp_path / "results.csv"
    p = cli("validate", "examples/messy_eval_results.csv", "--out", str(out))
    assert p.returncode == 1
    for kind in ("DUPLICATE_KEY", "NULL_REQUIRED", "OUT_OF_RANGE", "WRONG_TYPE"):
        assert kind in p.stdout
    assert p.stdout.splitlines()[-1] == f"4 faults in 12 rows, wrote {out}"
    written = list(csv.DictReader(out.open()))
    assert [r["fault"] for r in written] == ["DUPLICATE_KEY", "NULL_REQUIRED", "OUT_OF_RANGE", "WRONG_TYPE"]


def test_committed_results_csv_matches_fresh_output(tmp_path):
    out = tmp_path / "results.csv"
    cli("validate", "examples/messy_eval_results.csv", "--out", str(out))
    assert out.read_text() == (root / "examples" / "results.csv").read_text()


def test_clean_table_exits_0_with_no_faults(tmp_path):
    src = tmp_path / "clean.csv"
    src.write_text(HEADER + "alpha-7b,v1,mat-00,math,1,210,412,2026-06-01\n"
                   "alpha-7b,v1,mat-01,math,0,305,388,2026-06-02\n")
    p = cli("validate", str(src), "--out", str(tmp_path / "r.csv"))
    assert p.returncode == 0
    assert p.stdout.splitlines()[-1] == f"0 faults in 2 rows, wrote {tmp_path / 'r.csv'}"


def test_header_only_table_is_refused_not_passed(tmp_path):
    src = tmp_path / "empty.csv"
    src.write_text(HEADER)
    p = cli("validate", str(src), "--out", str(tmp_path / "r.csv"))
    assert p.returncode == 2 and "no data rows" in p.stderr


def test_wrong_header_is_refused(tmp_path):
    src = tmp_path / "bad.csv"
    src.write_text("a,b\n1,2\n")
    assert cli("validate", str(src), "--out", str(tmp_path / "r.csv")).returncode == 2


def test_schema_alone_accepts_text_in_an_integer_column():
    # why triage.py checks types itself: SQLite type affinity stores 'n/a' in an INTEGER column.
    conn = warehouse.connect()
    conn.execute("INSERT INTO eval_results(model,prompt_version,case_id,category,passed,latency_ms,tokens,run_date)"
                 " VALUES ('m','v1','c-0','math',1,200,'12x','2026-06-01')")
    assert conn.execute("SELECT tokens FROM eval_results").fetchone() == ("12x",)


def tables(path):
    p = cli("regress", path)
    assert p.returncode == 0, p.stderr
    cells = [[c.strip() for c in ln.strip("| ").split("|")] for ln in p.stdout.splitlines() if ln.startswith("| ")]
    cats = {(r[1], r[2]): r[4] for r in cells if len(r) == 5 and r[1] in ("v1", "v2")}
    rows = [r for r in cells if len(r) == 8 and r[1] in ("v1", "v2")]
    return p, cats, rows


def test_false_pass_item_mix_hides_a_category_drop():
    p, cats, rows = tables("examples/false_pass.csv")
    assert [r[-1] for r in rows] == ["baseline", "ok"]
    assert [r[3] for r in rows] == ["0.700", "0.740"]
    assert cats[("v1", "math")] == "0.500" and cats[("v2", "math")] == "0.300"
    assert p.stdout.splitlines()[-1].split("|")[-2].strip() == "ok"


def test_false_fail_item_mix_shift_reads_as_regression():
    p, cats, rows = tables("examples/false_fail.csv")
    assert [r[-1] for r in rows] == ["baseline", "REGRESSION"]
    assert cats[("v1", "math")] == cats[("v2", "math")] == "0.400"
    assert cats[("v1", "summarize")] == cats[("v2", "summarize")] == "0.900"


def test_regress_refuses_a_table_with_faults():
    p = cli("regress", "examples/messy_eval_results.csv")
    assert p.returncode == 1 and "refusing" in p.stderr
