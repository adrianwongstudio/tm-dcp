"""Every current district's live.json -> docs/api/v1/, the public API.

The page's own files use short field names and change whenever the page does.
These are the same figures under full names that other people's tools can rely
on: within v1 a field may be added, never renamed or removed. API.md documents
them.

Reads only files already built, so run it after build_all.py.

    uv run scripts/build_api.py
"""
import os, sys, json, shutil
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
        "success_plan_submitted": {"Y": True, "N": False}.get(c["csp"]),
        "goals_met": c["met"],
        "goals_reachable": c["ceil"],
        "highest_level_reachable": c["best"],
        "next_deadline": deadline,
        "goals": {name: GOAL_STATUS[s] for name, s in zip(GOALS, c["st"])},
        "counts": dict(zip(COUNTS, c["v"])),
    }


def district(did, live):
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


def write(doc, *parts):
    path = C.p("docs", "api", "v1", *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"), ensure_ascii=False)


def main():
    """Rewrite the whole folder, so a dissolved district's file goes with it."""
    index, _ = C.districts_from_index()
    shutil.rmtree(C.p("docs", "api", "v1"), ignore_errors=True)
    listed = []
    for region in index["regions"]:
        for did in region["d"]:
            path = C.p("docs", "d", did, "live.json")
            if not os.path.exists(path):
                continue
            with open(path, encoding="utf-8") as fh:
                doc = district(did, json.load(fh))
            write(doc, "districts", did, "clubs.json")
            listed.append({"id": did, "name": C.district_name(did), "region": region["r"],
                           "clubs": len(doc["clubs"]), "as_of": doc["as_of"],
                           "url": f"{BASE_URL}/districts/{did}/clubs.json"})
    write({"documentation": f"{C.SITE.get('repo_url')}/blob/main/API.md",
           "districts": listed}, "districts.json")
    print(f"published {len(listed)} districts to docs/api/v1")


if __name__ == "__main__":
    main()
