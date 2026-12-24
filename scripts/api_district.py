"""The public API's district files, as api_clubs.py is for the club ones."""

DASHBOARD = "dashboards.toastmasters.org"
LEVELS = ["distinguished", "select", "presidents", "smedley"]
GOALS = {"paid": "paid_clubs", "payments": "membership_payments", "dist": "distinguished_clubs"}
REQUIREMENTS = {"dsp": "district_success_plan", "training": "officer_training",
                "mkt": "marketing_plan", "comm": "communication_plan",
                "ra": "region_advisor_meetings"}


def forecast(did, f):
    """forecast.json. Too early in the year, the figures are null."""
    ready = f["status"] == "ok"
    return {
        "district": did,
        "program_year": f["py"],
        "as_of": f["asof_iso"],
        "status": f["status"],
        "chances": dict(zip(LEVELS, f["p"])) if ready else None,
        "goals": {name: {"projected": f["goals"][k]["proj"], "needed": f["goals"][k]["goal"],
                         "chance": f["goals"][k]["p_met"]}
                  for k, name in GOALS.items()} if ready else None,
        "weakest_goal": GOALS[f["weakest"]] if ready else None,
        "uses_district_history": f.get("own_history"),
        "past_accuracy_percent": f.get("accuracy_pct"),
    }


def district_goals(g):
    """The three district goals on one date, or None where the dashboard gave none."""
    return g and {name: {"base": g[k]["base"], "current": g[k]["now"],
                         "needed": dict(zip(LEVELS, g[k]["goals"]))} for k, name in GOALS.items()}


def requirements(reqs):
    return {name: reqs[k] for k, name in REQUIREMENTS.items() if k in reqs} if reqs else None


def month_ends(months):
    """District goals at each month end, oldest first."""
    return [{"as_of": m["asof_iso"], "goals": district_goals(m)}
            for m in sorted(months, key=lambda m: m["asof_iso"])]


def unit_goals(u):
    """A division's or an area's goals. Its base counts clubs, for both goals."""
    return {GOALS[k]: {"base": u["base"], "current": u[k], "needed": dict(zip(LEVELS, u["goals"][k]))}
            for k in ("paid", "dist")}


def divisions(found):
    return found and [{"division": d, **unit_goals(u),
                       "areas": [{"area": a, **unit_goals(v)} for a, v in u["areas"].items()]}
                      for d, u in found.items()]


def goals(did, live):
    """goals.json, from live.json: the open year for the district, divisions and areas."""
    return {
        "district": did,
        "program_year": live["py"],
        "as_of": live["asof_iso"],
        "source": DASHBOARD,
        "requirements": requirements(live["distreqs"]),
        "goals": district_goals(live["distgoals"]),
        "divisions": divisions(live["divgoals"]),
        "months": month_ends(live["distmonths"]),
    }


def goals_history(did, years):
    """goals-history.json, from distyears.json: the finished years."""
    return {
        "district": did,
        "source": DASHBOARD,
        "years": {py: {"requirements": requirements(y["reqs"]), "months": month_ends(y["months"])}
                  for py, y in years.items()},
    }
