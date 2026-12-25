"""District 21's weekly club results -> the Chartered Clubs in its HubSpot account.

Reads only files already built, so run it after build_all.py and standing.py.
Without --apply it counts what would change and updates nothing. Needs a HubSpot
service key that can read and write companies, in HUBSPOT_SERVICE_KEY.

    uv run scripts/hubspot.py [--apply]
"""
import os, sys, json, argparse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

DISTRICT = "21"
SKIP = {2279512}        # New Westminster is kept by hand
COMPANIES = "https://api.hubapi.com/crm/objects/2026-09/companies"
BATCH = 100
TI = "d21_ti_perf_"

# In the order of dcp.ROW_NAMES. Dues has no field: the row adds October and
# April together, and HubSpot keeps them apart.
ROWS = ["level1", "level2", "add_level2", "level3", "level4_path_dtm", "add_level4_path_dtm",
        "new_members_goal", "add_new_members_goal", "officers_trained_r1", "officers_trained_r2",
        None, "officer_list_on_time_count"]


def recorded(count):
    """The stored value of a Recorded / Not recorded dropdown."""
    return "recorded" if count else "not_recorded"


def award_possible(club):
    if club["csp"] == "N":
        return "None - no success plan"
    return club["best"] or "None - too few goals left"


def field_values(club, live, dues):
    """One club's live.json record as HubSpot field values."""
    november, may = club.get("vis", (0, 0))     # absent until the year's first visits
    values = {TI + name: count for name, count in zip(ROWS, club["v"]) if name}
    values |= {
        TI + "as_of": live["asof_iso"],
        TI + "program_year": live["py"],
        TI + "status": club["status"].lower(),
        TI + "goals_met": club["met"],
        TI + "active_members": club["md"],
        TI + "member_base": club["mb"],
        TI + "net_growth": club["ng"],
        TI + "csp": "yes" if club["csp"] == "Y" else "no",
        TI + "officer_list_on_time": recorded(club["v"][11]),
        TI + "nov_visit_credit": recorded(november),
        TI + "may_visit_credit": recorded(may),
        "d21_ti_highest_award_possible": award_possible(club),
        "d21_ti_next_deadline": f"{club['nd']} {club['ndl']}".strip(),
        "d21_ti_dues_status": dues.get(club["n"], "Not on the dues list"),
    }
    return {name: str(value) for name, value in values.items() if value is not None}


def built_clubs():
    """{club number: field values} from this district's built files."""
    def read(name):
        with open(C.p("docs", "d", DISTRICT, name), encoding="utf-8") as fh:
            return json.load(fh)
    live = read("live.json")
    dues = {row["n"]: row["s"] for row in read("standing.json")["dues"]}
    return {int(c["n"]): field_values(c, live, dues) for c in live["clubs"]}


def changes(companies, built):
    """([{id, properties}] for the clubs that differ, how many clubs have no match)."""
    updates, unmatched = [], 0
    for company in companies:
        old = company["properties"]
        number = int(old["club_id"] or 0)
        if number in SKIP:
            continue
        if number not in built:
            unmatched += 1
            continue
        moved = {k: v for k, v in built[number].items() if (old.get(k) or "") != v}
        if moved:
            updates.append({"id": company["id"], "properties": moved})
    return updates, unmatched


def call(url, key, body=None):
    request = urllib.request.Request(
        url, json.dumps(body).encode() if body else None,
        {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def companies(key, fields):
    """Every Chartered Club in HubSpot with its current values."""
    url = f"{COMPANIES}?limit=100&properties={','.join(['club_id', *fields])}"
    found, page = [], call(url, key)
    while True:
        found += page["results"]
        if "paging" not in page:
            return found
        page = call(f"{url}&after={page['paging']['next']['after']}", key)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="update HubSpot")
    apply = parser.parse_args().apply
    key = os.environ["HUBSPOT_SERVICE_KEY"]

    built = built_clubs()
    updates, unmatched = changes(companies(key, next(iter(built.values()))), built)
    count = sum(len(u["properties"]) for u in updates)
    print(f"{len(updates)} clubs differ, {count} values; {unmatched} HubSpot clubs not in the district's report")
    if not apply:
        return
    for start in range(0, len(updates), BATCH):
        answer = call(f"{COMPANIES}/batch/update", key, {"inputs": updates[start:start + BATCH]})
        if answer.get("numErrors"):     # HubSpot answers 207, not an error, when only some fail
            sys.exit(f"HubSpot refused {answer['numErrors']} updates: {answer['errors'][0]['message']}")
    print("HubSpot updated")


if __name__ == "__main__":
    main()
