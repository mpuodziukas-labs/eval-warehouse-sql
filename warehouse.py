"""Build, load and query the eval-results warehouse (stdlib sqlite3 only)."""
import datetime
import pathlib
import random
import sqlite3

import analyst

ROOT = pathlib.Path(__file__).parent
COLS = "model,prompt_version,case_id,category,passed,latency_ms,tokens,run_date"

MODELS = {"alpha-7b": (0.72, 220), "beta-13b": (0.80, 340), "gamma-70b": (0.88, 780)}
VERSIONS = ["v1", "v2", "v3"]
CATEGORIES = {"math": -0.12, "code": -0.05, "summarize": 0.05, "extraction": 0.0, "safety": 0.08, "reasoning": -0.15}
VERSION_EFFECT = {("beta-13b", "v3"): -0.28, ("alpha-7b", "v2"): 0.06, ("gamma-70b", "v3"): 0.03}
CASES_PER_CATEGORY = 8
RUNS_PER_CASE = 8


def connect():
    conn = sqlite3.connect(":memory:")
    conn.executescript((ROOT / "schema.sql").read_text())
    conn.create_function("chi2_p", 1, analyst.chi2_p, deterministic=True)
    conn.create_function("diff_se", 4, analyst.diff_se, deterministic=True)
    return conn


def generate_rows(seed=42):
    rng = random.Random(seed)
    start = datetime.date(2026, 6, 1)
    rows = []
    for model, (base_p, base_ms) in MODELS.items():
        for v, version in enumerate(VERSIONS):
            for category, cat_effect in CATEGORIES.items():
                for c in range(CASES_PER_CATEGORY):
                    case_id = f"{category[:3]}-{c:02d}"
                    hard = (c % 4) * 0.04
                    p = base_p + cat_effect - hard + VERSION_EFFECT.get((model, version), 0.0)
                    p = min(0.98, max(0.02, p))
                    for r in range(RUNS_PER_CASE):
                        day = start + datetime.timedelta(days=7 * r + (c + v) % 7)
                        ms = max(20, int(rng.gauss(base_ms, base_ms * 0.35)))
                        rows.append((model, version, case_id, category, int(rng.random() < p), ms,
                                     rng.randint(80, 900), day.isoformat()))
    return rows


def load(conn, rows):
    conn.executemany(f"INSERT INTO eval_results({COLS}) VALUES (?,?,?,?,?,?,?,?)", rows)
    conn.commit()


# Planted case: B beats A overall but loses in every category because B ran mostly on easy cases.
# Control: B wins in both categories. Tuples: (scenario, model, category, runs, passes).
SIMPSON_ROWS = [
    ("planted", "A", "easy", 100, 90), ("planted", "A", "hard", 800, 240),
    ("planted", "B", "easy", 800, 640), ("planted", "B", "hard", 100, 20),
    ("control", "A", "easy", 400, 360), ("control", "A", "hard", 400, 120),
    ("control", "B", "easy", 400, 370), ("control", "B", "hard", 400, 140),
]

# Planted sample-ratio cases: 20000 assignment rows, planned split 50/50. (experiment, arm A, arm B)
SRM_ARMS = [("skewed_5500_4500", 5500, 4500), ("even_5040_4960", 5040, 4960)]

# Planted fan-out case: 100 runs, 60 pass. A passing run has 3 annotations, a failing run has 1.
FANOUT_RUNS = [(i, int(i <= 60)) for i in range(1, 101)]
FANOUT_ANNOTATIONS = [(i, f"ann{k}", "reviewed") for i, p in FANOUT_RUNS for k in range(3 if p else 1)]

# Planted judge case. Calibration: 100 human-positive items (judge passes 72), 100 human-negative (judge passes 18).
# Scored set: 1000 items, 200 truly pass (true rate 0.2); judge passes 140 of those and 160 of the other 800.
JUDGE_CALIBRATION = [(i, 1, int(i < 72)) for i in range(100)] + [(100 + i, 0, int(i < 18)) for i in range(100)]
JUDGE_SCORED = [(i, int(i < 140), 1) for i in range(200)] + [(200 + i, int(i < 160), 0) for i in range(800)]


def load_planted(conn):
    conn.executemany("INSERT INTO model_category_counts VALUES (?,?,?,?,?)", SIMPSON_ROWS)
    conn.executemany("INSERT INTO ab_assignments VALUES (?,?,?)",
                     [(exp, i, "A" if i < n_a else "B") for exp, n_a, n_b in SRM_ARMS for i in range(n_a + n_b)])
    conn.executemany("INSERT INTO fanout_runs VALUES (?,?)", FANOUT_RUNS)
    conn.executemany("INSERT INTO fanout_annotations VALUES (?,?,?)", FANOUT_ANNOTATIONS)
    conn.executemany("INSERT INTO judge_calibration VALUES (?,?,?)", JUDGE_CALIBRATION)
    conn.executemany("INSERT INTO judge_scored VALUES (?,?,?)", JUDGE_SCORED)
    conn.commit()


def queries():
    out = {}
    for path in sorted((ROOT / "queries").glob("*.sql")):
        text = path.read_text()
        meta = {}
        for line in text.splitlines():
            if line.startswith("-- name: "):
                meta["name"] = line[len("-- name: "):].strip()
            elif line.startswith("-- question: "):
                meta["question"] = line[len("-- question: "):].strip()
        out[meta["name"]] = {"question": meta["question"], "sql": text}
    return out


def render(cursor):
    heads = [d[0] for d in cursor.description]
    body = [["-" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v)) for v in row]
            for row in cursor.fetchall()]
    widths = [max(len(h), *(len(r[i]) for r in body)) if body else len(h) for i, h in enumerate(heads)]
    line = lambda cells: "| " + " | ".join(c.ljust(w) for c, w in zip(cells, widths)) + " |"
    return "\n".join([line(heads), "|" + "|".join("-" * (w + 2) for w in widths) + "|"] + [line(r) for r in body])
