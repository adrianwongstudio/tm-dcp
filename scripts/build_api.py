"""Every district's published files -> docs/api/v1/, the public API.

    clubs.json      live.json, the open year
    history.json    data.json, the finished years
    meetings.json   geo.json, where and when clubs meet
    forecast.json   forecast.json, the chance of finishing Distinguished

The page's own files use short field names and change whenever the page does.
These are the same figures under full names that other people's tools can rely
on: within v1 a field may be added, never renamed or removed. API.md documents
them.

Reads only files already built, so run it after whatever rebuilt them.

    uv run scripts/build_api.py
"""
import os, re, sys, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import dcp

BASE_URL = "https://adrianwongstudio.github.io/tm-dcp/api/v1"

# In the order of dcp.ROW_NAMES and dcp.GOAL_NAMES.
COUNTS = ["level_1_awards", "level_2_awards", "more_level_2_awards", "level_3_awards",
          "level_4_awards", "more_level_4_awards", "new_members", "more_new_members",
          "officers_trained_jun_aug", "officers_trained_nov_feb",
          "dues_on_time", "officer_list_on_time"]
GOALS = COUNTS[:8] + ["officers_trained", "dues_and_officer_list"]
GOAL_STATUS = {"m": "met", "o": "open", "d": "closed"}
PLAN = {"Y": True, "N": False}
LEVELS = ["distinguished", "select", "presidents", "smedley"]
DISTRICT_GOALS = {"paid": "paid_clubs", "payments": "membership_payments", "dist": "distinguished_clubs"}

# Officers type meeting details freely, and some include an email, a login or a phone number.
EMAIL = r"[\w.+-]@([\w-]*[a-z][\w-]*\.|gmail)"
LOGIN = r"pass(code|word)|\b(pwd|pswd|pw)\W*[:=]|(zoom|meeting|webex|mtg)\W*id\b|zoom\W*\d{9}"
JOIN_LINK = r"zoom\.us|meet\.google|teams\.microsoft|meeting\.tencent"
PRIVATE = re.compile(f"{EMAIL}|{LOGIN}|{JOIN_LINK}", re.I)
LONG_NUMBER = re.compile(r"\d(?:[ .()-]{0,2}\d){9,}")   # a phone or online meeting number


def club(c):
    """One club's live.json record under its published names."""
    deadline = {"date": c["nd"], "item": COUNTS[dcp.ROW_NAMES.index(c["ndl"])]} if c["nd"] else None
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
        "success_plan_submitted": PLAN.get(c["csp"]),
        "goals_met": c["met"],
        "goals_reachable": c["ceil"],
        "highest_level_reachable": c["best"],
        "next_deadline": deadline,
        "goals": {name: GOAL_STATUS[s] for name, s in zip(GOALS, c["st"])},
        "counts": dict(zip(COUNTS, c["v"])),
    }


def clubs(did, live):
    """The clubs.json document for one district."""
    return {
        "district": did,
        "program_year": live["py"],
        "as_of": live["asof_iso"],
        "updated": live["today"],
        "source": "dashboards.toastmasters.org",
        "targets": dict(zip(COUNTS, live["targets"])),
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
    """The history.json document: only the years this district held each club."""
    return {
        "district": did,
        "program_years": data["years"],
        "updated": data["generated"],
        "source": "dashboards.toastmasters.org",
        "targets": dict(zip(COUNTS, dcp.TARGETS)),
        "clubs": [{"number": c["n"], "name": c["m"],
                   "years": {py: club_year(y) for py, y in c["y"].items()}}
                  for c in sorted(data["clubs"], key=lambda c: c["n"])],
    }


def public_link(url):
    """A club's website, or None where it is blank or opens an online meeting."""
    return None if not url or PRIVATE.search(url) else url


def public_text(text):
    """What a club typed, or None where it is blank or holds something private."""
    return None if not text or PRIVATE.search(text) or LONG_NUMBER.search(text) else text


def meeting(c):
    """One club's geo.json record under its published names."""
    return {
        "number": c["n"],
        "name": c["m"],
        "division": c["d"],
        "area": c["a"],
        "latitude": c["lat"],
        "longitude": c["lng"],
        "address": public_text(c.get("ad")),
        "city": public_text(c.get("c")),
        "country": c.get("co"),
        "day": public_text(c.get("day")),
        "time": public_text(c.get("t")),
        "website": public_link(c.get("w")),
        "online_attendance": "v" in c,
        "membership_restricted": "r" in c,
    }


def meetings(did, geo):
    """The meetings.json document for one district."""
    return {
        "district": did,
        "updated": geo["generated"][:10],
        "source": "www.toastmasters.org/find-a-club",
        "clubs": [meeting(c) for c in geo["clubs"]],
    }


def forecast(did, f):
    """The forecast.json document. Too early in the year, the figures are null."""
    ready = f["status"] == "ok"
    return {
        "district": did,
        "program_year": f["py"],
        "as_of": f["asof_iso"],
        "status": f["status"],
        "chances": dict(zip(LEVELS, f["p"])) if ready else None,
        "goals": {name: {"projected": f["goals"][k]["proj"], "needed": f["goals"][k]["goal"],
                         "chance": f["goals"][k]["p_met"]}
                  for k, name in DISTRICT_GOALS.items()} if ready else None,
        "weakest_goal": DISTRICT_GOALS[f["weakest"]] if ready else None,
        "uses_district_history": f.get("own_history"),
        "past_accuracy_percent": f.get("accuracy_pct"),
    }


def read(did, name):
    """One of a district's built files, or None if it has none."""
    path = C.p("docs", "d", did, name)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write(doc, *parts):
    path = C.p("docs", "api", "v1", *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"), ensure_ascii=False)


def publish(did, name, doc):
    """Write one district file and return its address."""
    write(doc, "districts", did, name)
    return f"{BASE_URL}/districts/{did}/{name}"


def publish_history(did):
    data = read(did, "data.json")
    return publish(did, "history.json", history(did, data)) if data and data["years"] else None


def publish_current(did, region):
    """Every file for a district with an open year. Returns its index entry."""
    doc = clubs(did, read(did, "live.json"))
    geo, chance = read(did, "geo.json"), read(did, "forecast.json")
    return {
        "id": did,
        "name": C.district_name(did),
        "region": region,
        "clubs": len(doc["clubs"]),
        "as_of": doc["as_of"],
        "url": publish(did, "clubs.json", doc),
        "history_url": publish_history(did),
        "meetings_url": publish(did, "meetings.json", meetings(did, geo)) if geo else None,
        "forecast_url": publish(did, "forecast.json", forecast(did, chance)) if chance else None,
    }


def main():
    """Rewrite the whole folder, so a dissolved district's old files go with it."""
    index, _ = C.districts_from_index()
    shutil.rmtree(C.p("docs", "api", "v1"), ignore_errors=True)
    current = [publish_current(did, region["r"]) for region in index["regions"]
               for did in region["d"] if os.path.exists(C.p("docs", "d", did, "live.json"))]
    dissolved = [{"id": did, "name": C.district_name(did), "history_url": publish_history(did)}
                 for did in index["retired"]]
    write({"documentation": f"{C.SITE.get('repo_url')}/blob/main/API.md",
           "districts": current, "dissolved_districts": dissolved}, "districts.json")
    print(f"published {len(current)} districts and {len(dissolved)} dissolved ones to docs/api/v1")


if __name__ == "__main__":
    main()
