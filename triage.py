"""Check a CSV of eval rows against the eval_results rules, or run the regression query on it (stdlib only)."""
import argparse
import csv
import datetime
import sys

import warehouse

COLS = warehouse.COLS.split(",")
KEY = ("model", "prompt_version", "case_id", "run_date")
INT_RANGE = {"passed": (0, 1), "latency_ms": (0, None), "tokens": (0, None)}


def read_rows(path):
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLS:
            raise ValueError(f"header must be {','.join(COLS)}")
        return list(reader)


def check_row(row):
    """Return (fault, column) for the first fault in one row, or None."""
    for col in COLS:
        if row.get(col) is None or row[col].strip() == "":
            return "NULL_REQUIRED", col
    for col in INT_RANGE:
        try:
            int(row[col])
        except ValueError:
            return "WRONG_TYPE", col
    try:
        datetime.date.fromisoformat(row["run_date"])
    except ValueError:
        return "WRONG_TYPE", "run_date"
    for col, (lo, hi) in INT_RANGE.items():
        v = int(row[col])
        if v < lo or (hi is not None and v > hi):
            return "OUT_OF_RANGE", col
    return None


def validate(rows):
    faults, seen = [], set()
    for n, row in enumerate(rows, 1):
        hit = check_row(row)
        if hit:
            faults.append({"row": n, "fault": hit[0], "column": hit[1], "value": row.get(hit[1]) or ""})
            continue
        key = tuple(row[c] for c in KEY)
        if key in seen:
            faults.append({"row": n, "fault": "DUPLICATE_KEY", "column": ",".join(KEY), "value": "/".join(key)})
        seen.add(key)
    return faults


def load_rows(path):
    try:
        rows = read_rows(path)
    except (OSError, ValueError) as e:
        print(f"triage: {e}", file=sys.stderr)
        sys.exit(2)
    if not rows:
        print("triage: no data rows", file=sys.stderr)
        sys.exit(2)
    return rows


def cmd_validate(args):
    rows = load_rows(args.file)
    faults = validate(rows)
    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["row", "fault", "column", "value"], lineterminator="\n")
        w.writeheader()
        w.writerows(faults)
    for x in faults:
        print(f"row {x['row']}: {x['fault']} in {x['column']} (value '{x['value']}')")
    print(f"{len(faults)} faults in {len(rows)} rows, wrote {args.out}")
    return 1 if faults else 0


BY_CATEGORY = ("SELECT model, prompt_version, category, COUNT(*) AS runs, "
               "ROUND(1.0 * SUM(passed) / COUNT(*), 3) AS pass_rate "
               "FROM eval_results GROUP BY model, prompt_version, category "
               "ORDER BY model, CAST(SUBSTR(prompt_version, 2) AS INTEGER), category")


def cmd_regress(args):
    rows = load_rows(args.file)
    if validate(rows):
        print("triage: refusing, run `validate` first: the table has faults", file=sys.stderr)
        return 1
    conn = warehouse.connect()
    warehouse.load(conn, [(r["model"], r["prompt_version"], r["case_id"], r["category"], int(r["passed"]),
                           int(r["latency_ms"]), int(r["tokens"]), r["run_date"]) for r in rows])
    print(f"loaded {len(rows)} rows from {args.file}\n")
    print("by category (the regression query does not read this)\n")
    print(warehouse.render(conn.execute(BY_CATEGORY)))
    print("\nregression query\n")
    print(warehouse.render(conn.execute(warehouse.queries()["pass_rate_regression"]["sql"])))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="list faults, write results.csv, exit 1 if any")
    v.add_argument("file")
    v.add_argument("--out", required=True)
    v.set_defaults(fn=cmd_validate)
    r = sub.add_parser("regress", help="run the pass_rate_regression query on a clean CSV")
    r.add_argument("file")
    r.set_defaults(fn=cmd_regress)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
