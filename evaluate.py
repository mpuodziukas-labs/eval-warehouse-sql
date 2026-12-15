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


if __name__ == "__main__":
    print(report(), end="")
