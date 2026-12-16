import ast
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import evaluate
import warehouse


# covers: R1
def test_evaluate_command_prints_the_header_and_exits_zero():
    p = subprocess.run([sys.executable, str(ROOT / "evaluate.py")], capture_output=True, text=True, cwd=ROOT)
    assert p.returncode == 0
    assert p.stdout.splitlines()[0] == "loaded 3456 synthetic eval rows (seed 42)"


# covers: R4
def test_the_planted_regressions_are_the_only_two_flagged_rows():
    flagged = [l for l in evaluate.report().splitlines() if l.rstrip().endswith("| REGRESSION |")]
    cells = [[c.strip() for c in l.strip("|").split("|")] for l in flagged]
    assert [(c[0], c[1], c[5]) for c in cells] == [("alpha-7b", "v3", "-0.089"), ("beta-13b", "v3", "-0.284")]


# covers: R7
def test_default_seed_generates_exactly_3456_rows():
    assert len(warehouse.generate_rows()) == 3456


# covers: R9
def test_code_imports_only_the_standard_library():
    for f in ("warehouse.py", "evaluate.py"):
        tree = ast.parse((ROOT / f).read_text())
        mods = {n.names[0].name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)}
        mods |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        local = {"warehouse", "analyst"}
        assert mods - local <= sys.stdlib_module_names, (f, mods)
