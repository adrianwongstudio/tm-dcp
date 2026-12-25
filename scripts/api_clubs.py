"""The public API's club files: each function turns a built file into its
documented form. build_api.py writes them, and docs/api/index.html describes them.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dcp

DASHBOARD = "dashboards.toastmasters.org"
REPORTS = "www.toastmasters.org daily reports"

# In the order of dcp.ROW_NAMES and dcp.GOAL_NAMES.
COUNTS = ["level_1_awards", "level_2_awards", "more_level_2_awards", "level_3_awards",
          "level_4_awards", "more_level_4_awards", "new_members", "more_new_members",
          "officers_trained_jun_aug", "officers_trained_nov_feb",
          "dues_on_time", "officer_list_on_time"]
GOALS = COUNTS[:8] + ["officers_trained", "dues_and_officer_list"]
GOAL_STATUS = {"m": "met", "o": "open", "d": "closed"}
PLAN = {"Y": True, "N": False}
TARGETS = dict(zip(COUNTS, dcp.TARGETS))
MONTH_COLUMNS = ["number", "division", "area", "members", "member_base", "goals_met",
                 "recognition", "success_plan_submitted", *COUNTS]


def club(c):
    """One club's open year."""
    deadline = {"date": c["nd"], "item": COUNTS[dcp.ROW_NAMES.index(c["ndl"])]} if c["nd"] else None
    visits = c.get("vis")
    return {
        "number": c["n"],
        "name": c["m"],
        "division": c["d"],
        "area": c["a"],
        "status": c["status"],
        "members": c["md"],
        "member_base": c["mb"],
        "net_growth": c["ng"],
        "membership_requirement_met": c["memok"],
        "membership_level": c["memlv"],
        "success_plan_submitted": PLAN.get(c["csp"]),
        "goals_met": c["met"],
        "goals_reachable": c["ceil"],
        "highest_level_reachable": c["best"],
        "next_deadline": deadline,
        "area_director_visits": {"november": bool(visits[0]), "may": bool(visits[1])} if visits else None,
        "goals": {name: GOAL_STATUS[s] for name, s in zip(GOALS, c["st"])},
        "counts": dict(zip(COUNTS, c["v"])),
    }


def clubs(did, live):
    """clubs.json, from live.json."""
    return {
        "district": did,
        "program_year": live["py"],
        "as_of": live["asof_iso"],
        "updated": live["today"],
        "source": DASHBOARD,
        "targets": TARGETS,
        "clubs": sorted((club(c) for c in live["clubs"]), key=lambda c: c["number"]),
    }


def club_year(y):
    """One club's finished year."""
    return {
        "division": y["d"],
        "area": y["a"],
        "members": y["md"],
        "member_base": y["mb"],
        "goals_met": y["f"],
        "recognition": y["st"] or None,
        "success_plan_submitted": PLAN.get(y["csp"]),
        "counts": dict(zip(COUNTS, y["g"])),
    }


def history(did, data):
    """history.json, from data.json: only the years this district held each club."""
    return {
        "district": did,
        "program_years": data["years"],
        "updated": data["generated"],
        "source": DASHBOARD,
        "targets": TARGETS,
        "clubs": [{"number": c["n"], "name": c["m"],
                   "years": {py: club_year(y) for py, y in c["y"].items()}}
                  for c in sorted(data["clubs"], key=lambda c: c["n"])],
    }


def month_row(r):
    """One club's month end, in the order of MONTH_COLUMNS."""
    number, counts, base, members, plan, recognition, division, area, met = r
    return [number, division, area, members, base, met, recognition or None, PLAN.get(plan), *counts]


def months(did, py, archive):
    """months/<year>.json, from data/monthly. Rows, not objects: a million club-months
    would repeat every field name a million times."""
    return {
        "district": did,
        "program_year": py,
        "source": DASHBOARD,
        "targets": TARGETS,
        "columns": MONTH_COLUMNS,
        "months": {month: [month_row(r) for r in rows] for month, rows in sorted(archive.items()) if rows},
    }


def meeting(c):
    """Where and when one club meets, in its own words."""
    return {
        "number": c["n"],
        "name": c["m"],
        "division": c["d"],
        "area": c["a"],
        "latitude": c["lat"],
        "longitude": c["lng"],
        "address": c.get("ad"),
        "city": c.get("c"),
        "country": c.get("co"),
        "day": c.get("day"),
        "time": c.get("t"),
        "website": c.get("w"),
        "online_attendance": "v" in c,
        "membership_restricted": "r" in c,
    }


def meetings(did, geo):
    """meetings.json, from geo.json."""
    return {
        "district": did,
        "updated": geo["generated"][:10],
        "source": "www.toastmasters.org/find-a-club",
        "clubs": [meeting(c) for c in geo["clubs"]],
    }


def to_chase(r):
    """One row of a daily report, whose areas are not zero-padded as they are elsewhere."""
    return {
        "number": r["n"],
        "name": r["m"],
        "division": r["d"] or None,
        "area": r["a"].zfill(2) if r["a"] else None,
        "status": r["s"],
        "period": f"{r['y']}-{r['mo']:02d}",
    }


def under_eight(oct1):
    """The block runs to twelve members, now or in October; this field is October's under eight."""
    return [{"number": c["n"], "name": c["m"], "division": c["d"], "area": c["a"],
             "members": c["c"][0], "members_last_year": c["c"][1]}
            for c in oct1["clubs"] if c["c"][0] and c["c"][0] < 8]


def follow_up(did, standing, live):
    """follow-up.json, from standing.json and live.json's oct1 block."""
    return {
        "district": did,
        "program_year": live["py"],
        "source": REPORTS,
        "dues_renewals": [to_chase(r) for r in standing["dues"]],
        "officer_lists": [to_chase(r) for r in standing["officers"]],
        "success_plans": [to_chase(r) for r in standing["plan"]],
        "under_eight_on_october_1": under_eight(live["oct1"]) if live["oct1"] else None,
    }


def coaches(did, pending, names):
    """coaches.json. `names` maps club number to name; a coached club may not be listed."""
    return {
        "district": did,
        "source": REPORTS,
        "clubs": [{"number": n, "name": names.get(n),
                   "coaches": [{"name": name, "since": since} for name, since in rows]}
                  for n, rows in sorted(pending.items())],
    }
