"""Tests that a failed or empty answer costs only itself: last week's figures
stand, and nothing empty is archived as if it were the month's report.

    uv run scripts/test_failed_fetches.py
"""
import os, sys, json, datetime, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import build_district as B
import build_monthly
import dashboards
import oct1

FAILED = []
HEADER = "Club Number,Club Name,Goals Met,Active Members\n"
REPORT = HEADER + "123,Club,5,20\n"
GOOD = {"divgoals": {"A": {}}, "distgoals": {"asof_iso": "2026-12-20"},
        "distreqs": {"dsp": True}, "oct1": {"clubs": [{"n": "1"}]}}


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def rebuilt(old_year):
    """live.json after a build whose every extra page failed, over one built in old_year."""
    path = C.p("docs", "d", "21", "live.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"py": old_year, "clubs": [{"n": "1", "vis": [1, 0]}], **GOOD}, fh)
    B.build_history = lambda d: {"clubs": [], "years": []}
    B.build_live = lambda d: {"py": "2026-2027", "clubs": [{"n": "1", "m": "Club"}]}
    B.write("21")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def monthly(answers, current):
    """(result, stored months) of July and August 2026, each answered in turn."""
    root = tempfile.mkdtemp()
    C.p = lambda *parts: os.path.join(root, *parts)
    replies = iter(answers)
    C.get = lambda url, **kw: next(replies)
    result = build_monthly.build("21", "2026-2027", datetime.date(2026, 9, 10), current)
    return result, sorted(C.load_monthly("2026-2027", "21"))


def main():
    root = tempfile.mkdtemp()
    C.p = lambda *parts: os.path.join(root, *parts)
    C.get = lambda url, **kw: None
    dashboards.district_requirements.cache_clear()
    live = rebuilt("2026-2027")
    check("failed pages keep last week's figures", {k: live[k] for k in GOOD}, GOOD)
    check("and last week's visits", live["clubs"][0].get("vis"), [1, 0])
    live = rebuilt("2025-2026")
    check("but never last year's", [live[k] for k in GOOD], [None] * 4)
    check("nor last year's visits", live["clubs"][0].get("vis"), None)

    answers = iter([HEADER, REPORT])
    C.get = lambda url, **kw: next(answers)
    check("an empty October report reads as no clubs", oct1._snap("2025-2026", "21"), {})
    check("and is asked for again", len(oct1._snap("2025-2026", "21")), 1)

    check("an empty month for a district that exists is a failure, not stored",
          monthly([REPORT, HEADER], {"21"}), ((1, 1), ["2026-07"]))
    check("even as the year's first month", monthly([HEADER, REPORT], {"21"}), ((1, 1), ["2026-08"]))
    check("a district that no longer exists has empty months, stored once",
          monthly([HEADER, HEADER], set()), ((2, 0), ["2026-07", "2026-08"]))

    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
