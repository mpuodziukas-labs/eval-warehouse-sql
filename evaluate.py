"""One command: generate synthetic eval results, load them, run every query, print the tables."""
import warehouse
import sys


def report():
    conn = warehouse.connect()
    rows = warehouse.generate_rows()
    warehouse.load(conn, rows)
    parts = [f"loaded {len(rows)} synthetic eval rows (seed 42)"]
    for name, q in warehouse.queries().items():
        parts.append(f"\n## {name}\n{q['question']}\n\n{warehouse.render(conn.execute(q['sql']))}")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print("evaluate: unexpected argument: " + sys.argv[1], file=sys.stderr)
        sys.exit(2)
    print(report(), end="")
