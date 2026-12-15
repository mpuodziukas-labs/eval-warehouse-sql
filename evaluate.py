"""One command: generate synthetic eval results, load them, run every query, print the tables."""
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
    print(report(), end="")
    if sys.argv[1:] == ["--gate"]:
        db = warehouse.connect()
        warehouse.load(db, warehouse.generate_rows())
        sys.exit(gate(db, sys.stdout))
