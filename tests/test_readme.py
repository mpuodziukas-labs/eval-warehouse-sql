import pathlib
import sys

root = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(root))
import evaluate


# covers: R8
def test_readme_contains_exact_output():
    out = evaluate.report()
    assert out.strip(), "empty report"
    assert out in (root / "README.md").read_text(), "README output drifted from `python3 evaluate.py`"


# covers: R1
def test_report_is_deterministic():
    assert evaluate.report() == evaluate.report()


# covers: R1
def test_report_names_every_query():
    out = evaluate.report()
    for name in ("pass_rate_regression", "worst_categories", "latency_p95", "flaky_cases", "weekly_trend"):
        assert f"## {name}" in out
    assert "REGRESSION" in out
