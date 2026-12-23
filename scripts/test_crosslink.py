"""Tests for linking a club to its years in other districts.

    uv run scripts/test_crosslink.py
"""
import os, sys, json, datetime, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import crosslink

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def year(goals):
    return {"f": goals, "st": "", "d": "A", "a": "01"}


def club(n, **years):
    return {"n": n, "m": f"Club {n}", "d": "A", "a": "01",
            "y": {k.replace("y", "").replace("_", "-"): v for k, v in years.items()}}


def put(did, name, doc):
    path = C.p("docs", "d", did, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh)


def read(did, name):
    with open(C.p("docs", "d", did, name), encoding="utf-8") as fh:
        doc = json.load(fh)
    return {c["n"]: c for c in doc["clubs"]}, doc


def main():
    """Club 1 moved from district 10 to 20; club 2 from 10 to 30, which is new."""
    root = tempfile.mkdtemp()
    C.p = lambda *parts: os.path.join(root, *parts)
    C.today_local = lambda: datetime.date(2026, 12, 1)
    years, py = ["2024-2025", "2025-2026"], "2026-2027"
    live = lambda *ns: {"py": py, "clubs": [{"n": n, "m": f"Club {n}", "d": "B", "a": "02"} for n in ns]}
    put("10", "data.json", {"years": years, "clubs": [
        club("1", y2024_2025=year(3)), club("2", y2024_2025=year(2), y2025_2026=year(8)), club("4", y2025_2026=year(1))]})
    put("10", "live.json", live("4"))
    put("20", "data.json", {"years": years, "clubs": [club("1", y2025_2026=year(6))]})
    put("20", "live.json", live("1"))
    put("30", "data.json", {"years": [], "clubs": []})
    put("30", "live.json", live("2", "3"))

    for run in ("first", "second"):          # a rerun must not change the answer
        crosslink.main()
        clubs, _ = read("20", "data.json")
        check(f"{run} run: a moved club brings the year it earned elsewhere",
              clubs["1"]["ay"], {"2024-2025": {**year(3), "x": "10"}})
        check("and names the other district", clubs["1"]["o"], [["10", ["2024-2025"]]])
        clubs, _ = read("10", "data.json")
        check("a club that never moved is left alone", {"o", "ay"} & set(clubs["4"]), set())
        clubs, doc = read("30", "data.json")
        check("a new district gets its clubs' years", (list(clubs), doc["cyears"]), (["2"], years))
        check("under other districts' names", clubs["2"]["ay"]["2025-2026"]["x"], "10")
        check("and claims no finished years itself", (doc["years"], clubs["2"]["y"]), ([], {}))
        check("a climb is listed", [(r["n"], r["ch"]) for r in doc["imp"]], [("2", 6)])

    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
