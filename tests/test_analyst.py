import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import warehouse


def planted_db():
    conn = warehouse.connect()
    warehouse.load_planted(conn)
    return conn


def run(conn, name):
    return conn.execute(warehouse.queries()[name]["sql"]).fetchall()


# A1: Simpson reversal. Planted counts (runs, passes):
#   easy: A 100/90 = 0.900, B 800/640 = 0.800   hard: A 800/240 = 0.300, B 100/20 = 0.200
#   overall: A 330/900 = 0.367, B 660/900 = 0.733, so B wins overall and loses in both categories.
# Control: B wins in both categories, so no reversal.
def test_simpson_reversal_flag_on_planted_not_on_control():
    rows = run(planted_db(), "simpson_reversal")
    flags = {r[0]: r[5] for r in rows if r[1] == "overall"}
    assert flags == {"control": 0, "planted": 1}


def test_simpson_reversal_rates():
    rows = run(planted_db(), "simpson_reversal")
    planted = {r[1]: (round(r[2], 3), round(r[3], 3)) for r in rows if r[0] == "planted"}
    assert planted == {"overall": (0.367, 0.733), "easy": (0.9, 0.8), "hard": (0.3, 0.2)}
