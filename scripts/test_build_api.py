"""Tests for the public API files.

    uv run scripts/test_build_api.py
"""
import os, sys, json, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import build_api
import dcp

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


CLUB = {"n": "00000965", "m": "Abbotsford Sundown Club", "d": "H", "a": "72",
        "met": 2, "ceil": 9, "st": ["m", "o", "o", "o", "o", "o", "m", "o", "d", "o"],
        "v": [5, 1, 0, 0, 0, 0, 4, 2, 3, 4, 1, 0],
        "mb": 17, "md": 18, "ng": 1, "memok": False, "best": "President's",
        "csp": "Y", "status": "Active", "nd": "2027-02-28", "ndl": "Officers trained Nov-Feb",
        "vis": [1, 0]}
LIVE = {"py": "2026-2027", "asof_iso": "2026-12-22", "today": "2026-12-23",
        "targets": dcp.TARGETS, "clubs": [CLUB]}


def put(path, doc):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh)


def read(*parts):
    with open(C.p("docs", "api", "v1", *parts), encoding="utf-8") as fh:
        return json.load(fh)


def test_club():
    got = build_api.club(CLUB)
    check("a club has exactly the published fields", list(got), [
        "number", "name", "division", "area", "status", "members", "member_base",
        "net_growth", "membership_requirement_met", "success_plan_submitted",
        "goals_met", "goals_reachable", "highest_level_reachable",
        "next_deadline", "goals", "counts"])
    check("the club number keeps its leading zeros", got["number"], "00000965")
    check("ten goals, each by name", (len(got["goals"]), got["goals"]["level_1_awards"],
          got["goals"]["officers_trained"], got["goals"]["dues_and_officer_list"]),
          (10, "met", "closed", "open"))
    check("twelve counts, each by name", (len(got["counts"]), got["counts"]["new_members"],
          got["counts"]["officers_trained_nov_feb"]), (12, 4, 4))
    check("the next deadline says what is due", got["next_deadline"],
          {"date": "2027-02-28", "item": "officers_trained_nov_feb"})
    done = build_api.club(dict(CLUB, nd="", ndl="", csp="N"))
    check("nothing left to do is null", done["next_deadline"], None)
    check("no plan is false", done["success_plan_submitted"], False)
    check("a plan the export left out is null",
          build_api.club(dict(CLUB, csp=""))["success_plan_submitted"], None)


def test_files():
    root = tempfile.mkdtemp()
    C.p = lambda *parts: os.path.join(root, *parts)
    put(C.p("docs", "districts.json"), {"regions": [{"r": "Region 01", "d": ["21", "49"]}],
                                        "retired": ["01"]})
    put(C.p("docs", "d", "21", "live.json"), LIVE)
    put(C.p("docs", "d", "01", "data.json"), {})
    put(C.p("docs", "api", "v1", "districts", "99", "clubs.json"), {})

    build_api.main()
    doc = read("districts", "21", "clubs.json")
    check("a district says which year and day it covers",
          (doc["district"], doc["program_year"], doc["as_of"], doc["updated"]),
          ("21", "2026-2027", "2026-12-22", "2026-12-23"))
    check("targets use the same names as counts",
          list(doc["targets"]), list(doc["clubs"][0]["counts"]))
    check("the index lists only districts with an open year", read("districts.json")["districts"], [
        {"id": "21", "name": "District 21", "region": "Region 01", "clubs": 1,
         "as_of": "2026-12-22",
         "url": "https://adrianwongstudio.github.io/tm-dcp/api/v1/districts/21/clubs.json"}])
    check("a district that has gone loses its file",
          os.path.exists(C.p("docs", "api", "v1", "districts", "99")), False)


if __name__ == "__main__":
    test_club()
    test_files()
    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)
