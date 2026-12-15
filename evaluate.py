"""One command: generate synthetic eval results, load them, run every query, print the tables."""
import analyst
import warehouse


def report():
    conn = warehouse.connect()
    rows = warehouse.generate_rows()
    warehouse.load(conn, rows)
    warehouse.load_planted(conn)
    parts = [f"loaded {len(rows)} synthetic eval rows (seed 42)"]
    for name, q in warehouse.queries().items():
        parts.append(f"\n## {name}\n{q['question']}\n\n{warehouse.render(conn.execute(q['sql']))}")
    return "\n".join(parts) + "\n"


def se_lines(conn):
    """One line per version step: delta in pass rate, its standard error and delta / se."""
    counts = conn.execute("SELECT model, prompt_version, COUNT(*), SUM(passed) FROM eval_results "
                          "GROUP BY model, prompt_version").fetchall()
    counts.sort(key=lambda r: (r[0], int(r[1][1:])))
    out, prev = [], None
    for model, version, runs, passes in counts:
        rate = passes / runs
        if prev and prev[0] == model:
            d, se = rate - prev[1], analyst.diff_se(prev[1], prev[2], rate, runs)
            out.append(f"{model} {version} delta {d:+.3f} se {se:.3f} z " + (f"{d / se:+.1f}" if se else "n/a"))
        prev = (model, rate, runs)
    return out


def gate(conn, out):
    """Write one verdict line; return 1 when any regression row reads REGRESSION, 2 on an empty table, else 0."""
    flags = [r[-1] for r in conn.execute(warehouse.queries()["pass_rate_regression"]["sql"])]
    if not flags:
        out.write("gate: no rows to check\n")
        return 2
    n = flags.count("REGRESSION")
    out.write(f"gate: {'FAIL' if n else 'PASS'}, {n} REGRESSION rows\n")
    return 1 if n else 0


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--se"]:
        db = warehouse.connect()
        warehouse.load(db, warehouse.generate_rows())
        print("\n".join(se_lines(db)))
        sys.exit(0)
    print(report(), end="")
    if sys.argv[1:] == ["--gate"]:
        db = warehouse.connect()
        warehouse.load(db, warehouse.generate_rows())
        sys.exit(gate(db, sys.stdout))
