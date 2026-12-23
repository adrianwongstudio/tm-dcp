"""Tests for reading the district list off the dashboard home page.

Runs against a saved fixture: the parse has to keep working when the site is
down, and a test that fetches is a test that fails for reasons of its own.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashboards as D

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "tests", "fixtures", "home.html")
FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def main():
    html = open(FIXTURE, encoding="utf-8", errors="replace").read()
    regions = D.parse_district_index(html)
    ids = [d for r in regions for d in r["d"]]

    check("fourteen regions", len(regions), 14)
    check("ninety-four districts", len(ids), 94)
    check("no district listed twice", len(set(ids)), 94)
    reqs = D.parse_district_requirements(html)
    check("every district has its four requirements", len(reqs), 94)
    check("district 49 has all but training", reqs["49"],
          {"dsp": True, "training": False, "mkt": True, "comm": True})
    def home(labels, marks):
        head = "".join(f"<td class='Grid_Table Grid_Title_top4'>{n}</td>" for n in labels)
        cells = "".join(f"<td class='Grid_Table Grid_Title_top5'><b>{m}</b></td>" for m in marks)
        return (f"<tr><td class='Grid_Title_top4'>Region 01</td>{head}</tr>"
                "<tr onclick=\"window.location.href='District.aspx?id=21&hideclub=1'\">"
                f"<td class='Grid_Table_left'></td><td class='Grid_Title_top5'>District 21</td>{cells}</tr>")
    check("a year that published two requirements",
          D.parse_district_requirements(home(["DSP", "Training"], "YN")),
          {"21": {"dsp": True, "training": False}})
    check("a year that published Region Advisor meetings",
          D.parse_district_requirements(home(["DSP", "Training", "Mkt Plan", "Comm Plan", "RA Mtgs"], "YYYNY")),
          {"21": {"dsp": True, "training": True, "mkt": True, "comm": False, "ra": True}})
    badged = home(["DSP", "Training"], "YY").replace(
        "<td class='Grid_Table_left'></td>",
        "<td class='Grid_Table_left'><img class='recog_status' src='images/D.png'/></td>")
    check("a recognised district carries a badge before its name",
          D.parse_district_requirements(badged), {"21": {"dsp": True, "training": True}})
    grey = home(["DSP", "Training"], "YY").replace(
        "<b>Y</b></td><td", "<span class='grayFont'>N</span></td><td", 1)
    check("a past year writes N in grey",
          D.parse_district_requirements(grey), {"21": {"dsp": False, "training": True}})
    check("regions are in dashboard order", [r["r"] for r in regions][:3],
          ["Region 01", "Region 02", "Region 03"])
    check("District 21 sits in Region 01",
          next(r["r"] for r in regions if "21" in r["d"]), "Region 01")
    check("the non-numeric districts survive",
          sorted(i for i in ids if not i.isdigit()), ["F", "U"])
    check("leading zeros are kept", "02" in ids, True)
    check("District 21 is not '021' or '21 '", [i for i in ids if i.strip() == "21"], ["21"])

    # The division page: goals are read from the goal row above each unit.
    goals_html = open(os.path.join(os.path.dirname(FIXTURE), "division116.html"),
                      encoding="utf-8", errors="replace").read()
    divs = D.parse_division_goals(goals_html)
    check("eight divisions", len(divs), 8)
    check("thirty-two areas", sum(len(d["areas"]) for d in divs.values()), 32)
    check("division A goals as the page shows them",
          (divs["A"]["base"], divs["A"]["paid"], divs["A"]["dist"],
           divs["A"]["goals"]), (17, 10, 0, {"paid": [17, 18, 19], "dist": [8, 9, 10]}))
    check("area 01 goals as the page shows them",
          divs["A"]["areas"]["01"]["goals"], {"paid": [4, 4, 5], "dist": [2, 3, 3]})
    check("area 01 actuals", (divs["A"]["areas"]["01"]["base"], divs["A"]["areas"]["01"]["paid"]), (4, 2))

    with open(os.path.join(os.path.dirname(__file__), "..", "tests", "fixtures",
                           "district21.html"), encoding="utf-8") as fh:
        district = D.parse_district_goals(fh.read())
    check("district snapshot date", district["asof_iso"], "2026-12-06")
    check("district paid clubs", district["paid"],
          {"base": 173, "now": 158, "goals": [175, 179, 182, 187]})
    check("district payments", district["payments"],
          {"base": 6406, "now": 3764, "goals": [6471, 6599, 6727, 6919]})
    check("district distinguished clubs", district["dist"],
          {"base": 173, "now": 0, "goals": [78, 87, 96, 104]})
    picked = open(os.path.join(os.path.dirname(FIXTURE), "district21.html"),
                  encoding="utf-8").read().replace(
        'selected="selected" value="">As of 6-Dec-2026',
        'value="">As of 6-Dec-2026</option><option selected="selected" value="12/1/2026">As of 1-Dec-2026')
    check("a chosen past date reads as that date",
          (D.parse_district_goals(picked) or {}).get("asof_iso"), "2026-12-01")
    check("a page with no goal tables", D.parse_district_goals("<html></html>"), None)

    csv_text = ('"Club","Nov Visit award","May Visit award"\n'
                '"00000396","1","0"\n"Month of Nov, As of 12/06/2026"\n')
    check("visit rounds by club, footer ignored",
          D.parse_club_visits(csv_text), {"00000396": [1, 0]})

    # A closed year lives under its own path, the open year only at the root.
    import datetime
    closed, now = "2023-2024", D.C.current_program_year()
    site = "https://dashboards.toastmasters.org"
    check("a closed year's address", D.export_url("21", closed),
          f"{site}/{closed}/export.aspx?type=CSV&report=clubperformance~21~~~{closed}")
    check("the open year's address", D.export_url("F", now, "divisionperformance"),
          f"{site}/export.aspx?type=CSV&report=divisionperformance~F~~~{now}")
    check("a dated report's address", D.export_url("21", closed, day=datetime.date(2023, 10, 5)),
          f"{site}/{closed}/export.aspx?type=CSV&report=clubperformance~21~10/05/2023~10/05/2023~{closed}")

    # A fetch that never lands must raise, not read as a district with no clubs.
    import common as C
    real_get = C.get
    try:
        C.get = lambda url, **kw: None
        try:
            D.club_performance("21", "2023-2024")
            raised = False
        except D.FetchError:
            raised = True
        check("a failed fetch raises FetchError", raised, True)
        C.get = lambda url, **kw: '"District"\n'
        text, _ = D.club_performance("21", "2023-2024")
        check("a header-only answer is not a failure", text, '"District"\n')
    finally:
        C.get = real_get

    print("FAILED" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
