"""Every district's built files -> docs/api/v1/, the public API.

The page's own files use short field names and change whenever the page does.
These are the same figures under full names that other people's tools can rely
on: within v1 a field may be added, never renamed or removed. api_clubs.py and
api_district.py hold the shape of each file, and docs/api/index.html documents them.

Reads only files already built, so run it after whatever rebuilt them.

    uv run scripts/build_api.py
"""
import os, sys, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_clubs
import api_district
import common as C

GUIDE_URL = "https://adrianwongstudio.github.io/tm-dcp/api/"
BASE_URL = GUIDE_URL + "v1"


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


def publish(did, name, build, source, *more):
    """Write one file from its source and return its address, or None without a source."""
    if source is None:
        return None
    write(build(did, source, *more), "districts", did, name)
    return f"{BASE_URL}/districts/{did}/{name}"


def publish_months(did):
    """{program year: address} for each year the month-end archive has clubs in."""
    out = {}
    for py in sorted(os.listdir(C.p("data", "monthly"))):
        archive = C.load_monthly(py, did)
        if any(archive.values()):
            name = f"months/{py}.json"
            write(api_clubs.months(did, py, archive), "districts", did, name)
            out[py] = f"{BASE_URL}/districts/{did}/{name}"
    return out


def publish_past(did, data):
    """The files a district keeps after it is dissolved."""
    return {
        "history_url": publish(did, "history.json", api_clubs.history, data if data["years"] else None),
        "goals_history_url": publish(did, "goals-history.json", api_district.goals_history,
                                     read(did, "distyears.json")),
        "months_urls": publish_months(did),
    }


def publish_current(did, region):
    """Every file for a district with an open year. Returns its index entry."""
    live, data = read(did, "live.json"), read(did, "data.json")
    names = {c["n"]: c["m"] for c in data["clubs"] + live["clubs"]}
    return {
        "id": did,
        "name": C.district_name(did),
        "region": region,
        "clubs": len(live["clubs"]),
        "as_of": live["asof_iso"],
        "url": publish(did, "clubs.json", api_clubs.clubs, live),
        "meetings_url": publish(did, "meetings.json", api_clubs.meetings, read(did, "geo.json")),
        "follow_up_url": publish(did, "follow-up.json", api_clubs.follow_up, read(did, "standing.json"), live),
        "coaches_url": publish(did, "coaches.json", api_clubs.coaches, read(did, "coaches.json"), names),
        "goals_url": publish(did, "goals.json", api_district.goals, live),
        "forecast_url": publish(did, "forecast.json", api_district.forecast, read(did, "forecast.json")),
        **publish_past(did, data),
    }


def main():
    """Rewrite the whole folder, so a dissolved district's old files go with it."""
    index, _ = C.districts_from_index()
    shutil.rmtree(C.p("docs", "api", "v1"), ignore_errors=True)
    current = [publish_current(did, region["r"]) for region in index["regions"]
               for did in region["d"] if os.path.exists(C.p("docs", "d", did, "live.json"))]
    dissolved = [{"id": did, "name": C.district_name(did), **publish_past(did, read(did, "data.json"))}
                 for did in index["retired"]]
    write({"documentation": GUIDE_URL,
           "districts": current, "dissolved_districts": dissolved}, "districts.json")
    print(f"published {len(current)} districts and {len(dissolved)} dissolved ones to docs/api/v1")


if __name__ == "__main__":
    main()
