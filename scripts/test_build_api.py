"""Tests for the public API files.

    uv run scripts/test_build_api.py
"""
import os, sys, gzip, json, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import api_clubs
import api_district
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
        "mb": 17, "md": 18, "ng": 1, "memok": False, "memlv": None, "best": "President's",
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
    got = api_clubs.club(CLUB)
    check("a club has exactly the published fields", list(got), [
        "number", "name", "division", "area", "status", "members", "member_base",
        "net_growth", "membership_requirement_met", "membership_level", "success_plan_submitted",
        "goals_met", "goals_reachable", "highest_level_reachable",
        "next_deadline", "area_director_visits", "goals", "counts"])
    check("the club number keeps its leading zeros", got["number"], "00000965")
    check("ten goals, each by name", (len(got["goals"]), got["goals"]["level_1_awards"],
          got["goals"]["officers_trained"], got["goals"]["dues_and_officer_list"]),
          (10, "met", "closed", "open"))
    check("twelve counts, each by name", (len(got["counts"]), got["counts"]["new_members"],
          got["counts"]["officers_trained_nov_feb"]), (12, 4, 4))
    check("the next deadline says what is due", got["next_deadline"],
          {"date": "2027-02-28", "item": "officers_trained_nov_feb"})
    check("visits by round", got["area_director_visits"], {"november": True, "may": False})
    check("visits nobody reported are null",
          api_clubs.club({k: v for k, v in CLUB.items() if k != "vis"})["area_director_visits"], None)
    grew = api_clubs.club(dict(CLUB, md=15, ng=4, memok=True, memlv="Distinguished"))
    check("the membership requirement met, and the highest level it is met for",
          (got["membership_requirement_met"], got["membership_level"],
           grew["membership_requirement_met"], grew["membership_level"]),
          (False, None, True, "Distinguished"))
    done = api_clubs.club(dict(CLUB, nd="", ndl="", csp="N"))
    check("nothing left to do is null", done["next_deadline"], None)
    check("no plan is false", done["success_plan_submitted"], False)
    check("a plan the export left out is null",
          api_clubs.club(dict(CLUB, csp=""))["success_plan_submitted"], None)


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
    got = api_clubs.history("21", HIST)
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
    got = api_clubs.meeting(PLACE)
    check("a meeting has exactly the published fields", list(got), [
        "number", "name", "division", "area", "latitude", "longitude", "address", "city",
        "country", "day", "time", "website", "online_attendance", "membership_restricted"])
    check("flags are true or false", (got["online_attendance"], got["membership_restricted"]),
          (True, False))
    bare = api_clubs.meeting({k: PLACE[k] for k in ("n", "m", "d", "a", "lat", "lng")})
    check("a detail the club left out is null", (bare["address"], bare["website"]), (None, None))
    typed = "Zoom ID 123 Pass 58, someone@example.org"
    check("details are published as the club typed them",
          api_clubs.meeting(dict(PLACE, ad=typed))["address"], typed)


def test_forecast():
    got = api_district.forecast("21", FORECAST)
    check("a chance for each level", got["chances"], {
        "distinguished": 0.134, "select": 0.092, "presidents": 0.044, "smedley": 0.024})
    check("each goal by name", got["goals"]["paid_clubs"],
          {"projected": 158.0, "needed": 175, "chance": 0.134})
    check("the weakest goal uses the same name", got["weakest_goal"], "paid_clubs")
    early = api_district.forecast("21", {"py": "2026-2027", "asof_iso": "2026-08-31", "status": "too_early"})
    check("too early has the same fields, empty", (list(early) == list(got), early["status"],
          early["chances"], early["goals"]), (True, "too_early", None, None))


TIERS = {"base": 173, "now": 158, "goals": [175, 179, 182, 187]}
MONTH = {"asof_iso": "2026-11-30", "paid": TIERS, "payments": TIERS, "dist": TIERS}
UNIT = {"base": 17, "paid": 14, "dist": 0, "goals": {"paid": [17, 18, 19], "dist": [8, 9, 10]}}
LIVE.update({
    "distgoals": dict(MONTH, asof_iso="2026-12-22"),
    "distreqs": {"dsp": True, "training": True, "mkt": False, "comm": True},
    "distmonths": [MONTH, dict(MONTH, asof_iso="2026-10-31")],
    "divgoals": {"A": dict(UNIT, areas={"01": UNIT})},
    "oct1": {"years": [2026, 2025], "limit": 12, "clubs": [
        {"n": "01827173", "m": "PARAKEETS", "d": "F", "a": "50", "c": [1, None]},
        {"n": "00000008", "m": "Eight", "d": "F", "a": "50", "c": [8, 7]},
        {"n": "00000009", "m": "New", "d": "F", "a": "50", "c": [None, None]}]}})
STANDING = {"dues": [{"n": "00006382", "m": "Advocates", "d": "A", "a": "2",
                      "s": "Renewals not here", "mo": 10, "y": 2026}],
            "officers": [{"n": "00006382", "m": "Advocates", "d": "A", "a": "",
                          "s": "List Not Here", "mo": 1, "y": 2027}], "plan": []}
COACHES = {"00000965": [["Pat Example, DTM", "2026-10-24"]], "00000001": [["Sam Example", "2026-01-02"]]}
MONTHS = {"2025-08": [["00000965", [5, 1, 0, 0, 0, 0, 4, 2, 3, 4, 1, 0], 17, 18, "Y", "", "H", "72", 2]],
          "2025-07": []}


def test_goals():
    got = api_district.goals("21", LIVE)
    needed = {"distinguished": 175, "select": 179, "presidents": 182, "smedley": 187}
    check("a district goal has its base, figure and four levels", got["goals"]["paid_clubs"],
          {"base": 173, "current": 158, "needed": needed})
    check("requirements by name", got["requirements"], {
        "district_success_plan": True, "officer_training": True, "marketing_plan": False,
        "communication_plan": True})
    check("months run oldest first", [m["as_of"] for m in got["months"]], ["2026-10-31", "2026-11-30"])
    a = got["divisions"][0]
    check("a division has three levels", (a["division"], a["paid_clubs"]), (
        "A", {"base": 17, "current": 14, "needed": {"distinguished": 17, "select": 18, "presidents": 19}}))
    check("and its areas", (a["areas"][0]["area"], a["areas"][0]["distinguished_clubs"]["current"]), ("01", 0))
    bare = api_district.goals("21", dict(LIVE, distgoals=None, distreqs=None, divgoals=None))
    check("figures the dashboard did not give are null",
          (bare["goals"], bare["requirements"], bare["divisions"]), (None, None, None))
    past = api_district.goals_history("21", {"2024-2025": {"months": [MONTH], "reqs": {"dsp": True}}})
    check("finished years by name", (list(past["years"]), past["years"]["2024-2025"]["requirements"],
          past["years"]["2024-2025"]["months"][0]["goals"]["paid_clubs"]["current"]),
          (["2024-2025"], {"district_success_plan": True}, 158))


def test_follow_up():
    got = api_clubs.follow_up("21", STANDING, LIVE)
    check("dues to chase, with the area as other files write it", got["dues_renewals"], [
        {"number": "00006382", "name": "Advocates", "division": "A", "area": "02",
         "status": "Renewals not here", "period": "2026-10"}])
    check("officer lists; a missing area is null",
          [(c["area"], c["period"]) for c in got["officer_lists"]], [(None, "2027-01")])
    check("nobody to chase is an empty list", got["success_plans"], [])
    check("only clubs under eight in October", got["under_eight_on_october_1"], [
        {"number": "01827173", "name": "PARAKEETS", "division": "F", "area": "50",
         "members": 1, "members_last_year": None}])
    check("before the October report it is null",
          api_clubs.follow_up("21", STANDING, dict(LIVE, oct1=None))["under_eight_on_october_1"], None)


def test_coaches():
    got = api_clubs.coaches("21", COACHES, {"00000965": "Abbotsford Sundown Club"})
    check("coaches by club", got["clubs"], [
        {"number": "00000001", "name": None, "coaches": [{"name": "Sam Example", "since": "2026-01-02"}]},
        {"number": "00000965", "name": "Abbotsford Sundown Club",
         "coaches": [{"name": "Pat Example, DTM", "since": "2026-10-24"}]}])


def test_months():
    got = api_clubs.months("21", "2025-2026", MONTHS)
    check("a month with no clubs is left out", list(got["months"]), ["2025-08"])
    row = got["months"]["2025-08"][0]
    check("a value for every column", len(row), len(got["columns"]))
    check("in the order of the columns", {k: v for k, v in zip(got["columns"], row)}, {
        "number": "00000965", "division": "H", "area": "72", "members": 18, "member_base": 17,
        "goals_met": 2, "recognition": None, "success_plan_submitted": True,
        **dict(zip(api_clubs.COUNTS, CLUB["v"]))})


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
    put(C.p("docs", "d", "21", "standing.json"), STANDING)
    put(C.p("docs", "d", "21", "coaches.json"), COACHES)
    put(C.p("docs", "d", "21", "distyears.json"), {"2025-2026": {"months": [MONTH], "reqs": {}}})
    for did, months in (("21", MONTHS), ("201", {"2025-07": []})):
        path = C.monthly_path("2025-2026", did)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with gzip.open(path, "wt", encoding="utf-8") as fh:
            json.dump(months, fh)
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
        "meetings_url": f"{base}/21/meetings.json", "forecast_url": f"{base}/21/forecast.json",
        "goals_url": f"{base}/21/goals.json", "goals_history_url": f"{base}/21/goals-history.json",
        "follow_up_url": f"{base}/21/follow-up.json", "coaches_url": f"{base}/21/coaches.json",
        "months_urls": {"2025-2026": f"{base}/21/months/2025-2026.json"}})
    check("a new district has null for what it lacks",
          [index["districts"][1][k] for k in ("history_url", "meetings_url", "forecast_url",
          "goals_history_url", "follow_up_url", "coaches_url", "months_urls")], [None] * 6 + [{}])
    check("a dissolved district keeps its finished years", index["dissolved_districts"], [
        {"id": "01", "name": "District 01", "history_url": f"{base}/01/history.json",
         "goals_history_url": None, "months_urls": {}}])
    put(C.p("docs", "d", "201", "coaches.json"), {})
    build_api.main()
    check("a district with no coaches has an empty list", read("districts", "201", "coaches.json")["clubs"], [])
    check("a district that has gone loses its file",
          os.path.exists(C.p("docs", "api", "v1", "districts", "99")), False)


if __name__ == "__main__":
    test_club()
    test_history()
    test_meetings()
    test_forecast()
    test_goals()
    test_follow_up()
    test_coaches()
    test_months()
    test_files()
    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)
