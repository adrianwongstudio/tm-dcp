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


YEAR = {"f": 9, "st": "Select Distinguished", "mb": 14, "md": 19, "csp": "Y", "d": "H", "a": "72",
        "g": [4, 2, 0, 2, 1, 1, 4, 8, 4, 7, 2, 1]}
HIST = {"years": ["2024-2025", "2025-2026"], "generated": "2026-09-13", "clubs": [
    {"n": "00000965", "m": "Abbotsford Sundown Club", "d": "H", "a": "72",
     "y": {"2024-2025": dict(YEAR, st="", csp=""), "2025-2026": YEAR},
     "ay": {"2023-2024": {"x": "96"}}}]}
PLACE = {"n": "00000059", "m": "Vancouver Toastmasters Club", "d": "E", "a": "41",
         "lat": 49.2744, "lng": -123.16058, "ad": "2401 Point Grey Road, Vancouver, V6K 1A1",
         "c": "Vancouver", "co": "Canada", "day": "Mondays", "t": "7:00pm",
         "w": "https://www.tmclub59.com/", "v": 1}
GEO = {"district": "21", "generated": "2026-12-02 07:18 MST", "clubs": [PLACE]}
GOAL = {"proj": 158.0, "goal": 175, "p_met": 0.134, "band": "unlikely"}
FORECAST = {"py": "2026-2027", "asof_iso": "2026-11-30", "status": "ok",
            "p": [0.134, 0.092, 0.044, 0.024], "band": "unlikely",
            "goals": {"paid": GOAL, "payments": GOAL, "dist": GOAL}, "weakest": "paid",
            "own_history": True, "accuracy_pct": 83, "accuracy_years": ["2023-2024", "2025-2026"]}


def test_history():
    got = build_api.history("21", HIST)
    check("history says what it covers", (got["program_years"], got["updated"]),
          (["2024-2025", "2025-2026"], "2026-09-13"))
    years = got["clubs"][0]["years"]
    check("a club has only the years this district held it", list(years), ["2024-2025", "2025-2026"])
    check("a year has exactly the published fields", list(years["2025-2026"]), [
        "division", "area", "members", "member_base", "goals_met", "recognition",
        "success_plan_submitted", "counts"])
    check("recognition is the level earned", [y["recognition"] for y in years.values()],
          [None, "Select Distinguished"])
    check("a year that published no plans says null",
          [y["success_plan_submitted"] for y in years.values()], [None, True])


def test_meetings():
    got = build_api.meeting(PLACE)
    check("a meeting has exactly the published fields", list(got), [
        "number", "name", "division", "area", "latitude", "longitude", "address", "city",
        "country", "day", "time", "website", "online_attendance", "membership_restricted"])
    check("flags are true or false", (got["online_attendance"], got["membership_restricted"]),
          (True, False))
    bare = build_api.meeting({k: PLACE[k] for k in ("n", "m", "d", "a", "lat", "lng")})
    check("a detail the club left out is null", (bare["address"], bare["website"]), (None, None))
    for text in ("someone@gmail.com, Montreal", "someone@gmail for link", "Email: a@clubs., Mt Gravatt",
                 "Zoom ID # 123 Pass 58", "Online, passcode 1234",
                 "PW: 5515518", "https://us02web.zoom.us/j/123?pwd=x",
                 "Call 281-301-4813 for location", "+97455174037, Doha", "Zoom 711305684 always"):
        check(f"not published: {text}", build_api.public_text(text), None)
    for text in ("2nd Sat@14:00", "Library @ Main St., Dallas", "Grants Pass, 97526", "Fridays @6pm",
                 "Pak Plaza, PWD, PWD Society, Rawalpindi", "Suite 510, The Woodlands, 77380-3105"):
        check(f"published: {text}", build_api.public_text(text), text)
    page = "https://www.facebook.com/groups/409796539199184"
    check("a website may hold a long id", build_api.public_link(page), page)
    check("a website that opens a meeting is not published",
          build_api.public_link("https://meet.google.com/foe-chrt-qnr"), None)


def test_forecast():
    got = build_api.forecast("21", FORECAST)
    check("a chance for each level", got["chances"], {
        "distinguished": 0.134, "select": 0.092, "presidents": 0.044, "smedley": 0.024})
    check("each goal by name", got["goals"]["paid_clubs"],
          {"projected": 158.0, "needed": 175, "chance": 0.134})
    check("the weakest goal uses the same name", got["weakest_goal"], "paid_clubs")
    early = build_api.forecast("21", {"py": "2026-2027", "asof_iso": "2026-08-31", "status": "too_early"})
    check("too early has the same fields, empty", (list(early) == list(got), early["status"],
          early["chances"], early["goals"]), (True, "too_early", None, None))


def test_files():
    root = tempfile.mkdtemp()
    C.p = lambda *parts: os.path.join(root, *parts)
    base = "https://adrianwongstudio.github.io/tm-dcp/api/v1/districts"
    put(C.p("docs", "districts.json"), {"regions": [{"r": "Region 01", "d": ["21", "201"]}],
                                        "retired": ["01"]})
    put(C.p("docs", "d", "21", "live.json"), LIVE)
    put(C.p("docs", "d", "21", "data.json"), HIST)
    put(C.p("docs", "d", "21", "geo.json"), GEO)
    put(C.p("docs", "d", "21", "forecast.json"), FORECAST)
    put(C.p("docs", "d", "201", "live.json"), LIVE)
    put(C.p("docs", "d", "201", "data.json"), {"years": [], "clubs": []})
    put(C.p("docs", "d", "01", "data.json"), HIST)
    put(C.p("docs", "api", "v1", "districts", "99", "clubs.json"), {})

    build_api.main()
    doc = read("districts", "21", "clubs.json")
    check("a district says which year and day it covers",
          (doc["district"], doc["program_year"], doc["as_of"], doc["updated"]),
          ("21", "2026-2027", "2026-12-22", "2026-12-23"))
    check("targets use the same names as counts",
          list(doc["targets"]), list(doc["clubs"][0]["counts"]))
    check("meetings carry the day they were read",
          read("districts", "21", "meetings.json")["updated"], "2026-12-02")
    index = read("districts.json")
    check("a current district lists every file it has", index["districts"][0], {
        "id": "21", "name": "District 21", "region": "Region 01", "clubs": 1, "as_of": "2026-12-22",
        "url": f"{base}/21/clubs.json", "history_url": f"{base}/21/history.json",
        "meetings_url": f"{base}/21/meetings.json", "forecast_url": f"{base}/21/forecast.json"})
    check("a new district has null for what it lacks",
          [index["districts"][1][k] for k in ("history_url", "meetings_url", "forecast_url")], [None] * 3)
    check("a dissolved district keeps its finished years", index["dissolved_districts"], [
        {"id": "01", "name": "District 01", "history_url": f"{base}/01/history.json"}])
    check("a district that has gone loses its file",
          os.path.exists(C.p("docs", "api", "v1", "districts", "99")), False)


if __name__ == "__main__":
    test_club()
    test_history()
    test_meetings()
    test_forecast()
    test_files()
    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)
