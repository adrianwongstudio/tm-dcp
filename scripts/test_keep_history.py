"""Tests for the weekly build, which reuses finished years it already has.

    uv run scripts/test_keep_history.py
"""
import os, sys, json, datetime, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_district as B
import common as C
import crosslink
import dashboards

FAILED = []
YEARS = ["2024-2025", "2025-2026"]


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def put(did, name, doc):
    path = C.p("docs", "d", did, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh)


def read(did, name):
    with open(C.p("docs", "d", did, name), encoding="utf-8") as fh:
        return json.load(fh)


def history(generated, years=YEARS, **extra):
    return {"years": years, "clubs": [], "imp": [], "dec": [], "site": {"next_update": "old"},
            "generated": generated, **extra}


def refetched(generated, today, keep=True):
    """Whether a build on `today` fetches the years over a file from `generated`."""
    C.today_local = lambda: datetime.date.fromisoformat(today)
    if generated:
        put("21", "data.json", history(generated))
    asked = []
    B.build_history = lambda d: asked.append(d) or history(today)
    B.write("21", keep_history=keep)
    return bool(asked)


def main():
    root = tempfile.mkdtemp()
    C.p = lambda *parts: os.path.join(root, *parts)
    B.build_live = lambda d: {"clubs": []}

    check("no file yet: fetched", refetched(None, "2026-12-20"), True)
    check("fetched since 15 August: kept", refetched("2026-08-15", "2026-12-20"), False)
    doc = read("21", "data.json")
    check("a kept file still says when its years were fetched", doc["generated"], "2026-08-15")
    check("and carries the new update promise", doc["site"], B._site_for_publishing())
    check("still kept on 30 June", refetched("2026-08-15", "2027-06-30"), False)
    check("a new finished year on 1 July: fetched", refetched("2027-06-27", "2027-07-04"), True)
    check("fetched before the archive settled: fetched again",
          refetched("2027-08-08", "2027-08-22"), True)
    check("a full build always fetches", refetched("2026-12-13", "2026-12-20", keep=False), True)

    # An outage can answer a year with an empty report, which reads as a
    # district too young to have it.
    put("21", "data.json", history("2026-08-15"))
    B.build_history = lambda d: history("2027-08-15", years=YEARS[:1])
    C.today_local = lambda: datetime.date(2026, 12, 20)
    try:
        B.write("21")
        got = "written"
    except dashboards.FetchError:
        got = "FetchError"
    check("a build that lost a year already on file fails", got, "FetchError")
    check("and leaves the file alone", read("21", "data.json")["years"], YEARS)
    C.today_local = lambda: datetime.date(2031, 9, 1)
    B.write("21")
    check("a year that has left the window may go", read("21", "data.json")["years"], YEARS[:1])

    # A new district's clubs come from crosslink.py, which fills them afresh.
    # Club 2 has since left district 30, so its old row must not linger there.
    row = {"m": "Club", "d": "A", "a": "01"}
    ago = {"f": 5, "st": "", "d": "A", "a": "01"}
    put("10", "data.json", history("2026-09-01", clubs=[
        {"n": n, **row, "y": {"2025-2026": ago}} for n in ("1", "2")]))
    put("30", "data.json", history("2026-09-01", years=[], cyears=["2025-2026"], clubs=[
        {"n": n, **row, "y": {}, "ay": {"2025-2026": {**ago, "x": "10"}}} for n in ("1", "2")]))
    live = {"py": "2026-2027", "clubs": [{"n": "1", **row}]}
    C.today_local = lambda: datetime.date(2026, 12, 20)
    B.write("30", keep_history=True)
    put("30", "live.json", live)
    crosslink.main()
    check("a club that left a new district leaves its file",
          [c["n"] for c in read("30", "data.json")["clubs"]], ["1"])

    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
