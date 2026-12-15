"""Small helpers behind the analyst queries (stdlib only)."""
import math


def chi2_p(x):
    """Survival function of chi-square with 1 degree of freedom: P(X >= x) = erfc(sqrt(x / 2))."""
    return math.erfc(math.sqrt(x / 2))


def diff_se(p1, n1, p2, n2):
    """Unpooled standard error of the difference between two pass rates."""
    return math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)


def judge_exit(conn, out):
    """Print the judge_corrected table; return 1 with a reason line when the correction is refused."""
    import warehouse
    sql = warehouse.queries()["judge_corrected"]["sql"]
    status = conn.execute(sql).fetchall()[0][-1]
    out.write(warehouse.render(conn.execute(sql)) + "\n")
    if status != "ok":
        out.write(status + "\n")
    return 0 if status == "ok" else 1


if __name__ == "__main__":
    import sys
    import warehouse
    if sys.argv[1:] != ["judge"]:
        sys.exit("usage: python3 analyst.py judge")
    db = warehouse.connect()
    warehouse.load_planted(db)
    sys.exit(judge_exit(db, sys.stdout))
