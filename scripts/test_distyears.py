"""Tests for saving each finished year's district goals and requirements."""
import os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_distyears as Y
import dashboards as D

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def main():
    Y.club_list_dist = lambda d, py: None
    asked = []
    D.district_goals_on = lambda d, day, py: asked.append((d, day, py)) or {"asof_iso": day.isoformat()}
    D.year_requirements = lambda py: {"21": {"dsp": True, "training": False}}

    out = Y.build("21", ["2023-2024"], {})
    months = out["2023-2024"]["months"]
    check("every month end of the year, from its archive",
          [(asked[0][1], asked[-1][1]), len(asked), {a[2] for a in asked}],
          [(datetime.date(2023, 7, 31), datetime.date(2024, 6, 30)), 12, {"2023-2024"}])
    check("figures and requirements are kept by year",
          (months[0]["asof_iso"], months[-1]["asof_iso"], out["2023-2024"]["reqs"]),
          ("2023-07-31", "2024-06-30", {"dsp": True, "training": False}))

    asked.clear()
    Y.build("21", ["2023-2024"], out)
    check("a month already saved is not asked for again", asked, [])

    D.district_goals_on = lambda d, day, py: None
    D.year_requirements = lambda py: {}
    check("a failed fetch keeps what the file already held",
          Y.build("21", ["2023-2024"], out), out)
    check("a month the dashboard lacks is left out",
          Y.build("21", ["2023-2024"], {}), {"2023-2024": {"months": [], "reqs": {}}})
    check("a district with no finished years has none", Y.build("201", [], {}), {})

    june = lambda now: [{"asof_iso": "2022-06-30", "dist": {"now": now}}]
    Y.club_list_dist = lambda d, py: 31
    months = june(9)
    Y.use_club_list("21", "2021-2022", months)
    check("a June total below the club list takes the club list's count",
          months, [{"asof_iso": "2022-06-30", "dist": {"now": 31}, "dist_source": "club list"}])
    months = june(31)
    Y.use_club_list("21", "2022-2023", months)
    check("a June total that matches the club list is left alone", months, june(31))

    print("FAILED" if FAILED else "OK")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
