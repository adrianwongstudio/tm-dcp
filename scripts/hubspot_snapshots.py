"""District 21's latest Toastmasters figures -> dated snapshots in its HubSpot account.

The Trio dashboards read these records: one for the district, one per division
and one per club, all carrying the date Toastmasters gives. Without --apply it
prints what it would add and adds nothing. A date already in HubSpot is never
added twice. Needs a service key that can read companies and read and write
projects, in HUBSPOT_SERVICE_KEY.

    uv run scripts/hubspot_snapshots.py [--apply]
"""
import os, sys, csv, io, argparse, datetime
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import csvmap
import dashboards as D
from hubspot import BATCH, DISTRICT, TI, call, companies, recorded

API = "https://api.hubapi.com/crm"
PROJECTS = f"{API}/objects/2026-09/projects"
PIPELINE, STAGE = "TI Performance Snapshots", "Snapshot recorded"
PROJECT_TO_COMPANY = 1236
OURS = "d21_perf_"

# Export heading -> field, for the figures a club, a division and the district all have.
PROGRESS = {
    "Mem. Base": "member_base", "Active Members": "active_members", "Net Growth": "net_growth",
    "Goals Met": "goals_met", "Level 1s": "level1", "Level 2s or EOM": "level2",
    "Add. Level 2s or EOM": "add_level2", "Level 3s": "level3",
    "Level 4s, Path Completions, or DTM Awards": "level4_path_dtm",
    "Add. Level 4s, Path Completions, or DTM award": "add_level4_path_dtm",
    "New Members": "new_members_goal", "Add. New Members": "add_new_members_goal",
    "Off. Trained Round 1": "officers_trained_r1", "Off. Trained Round 2": "officers_trained_r2",
}
PAYMENTS = {
    "New": "new_transactions", "Late Ren.": "late_renewals", "Oct. Ren.": "oct_renewals",
    "Apr. Ren.": "apr_renewals", "Total Ren.": "total_renewals",
    "Total Chart": "total_charter_memberships", "Total to Date": "total_to_date",
}
CREDITS = {
    "Mem. dues on time Oct": "dues_on_time_oct", "Mem. dues on time Apr": "dues_on_time_apr",
    "October Renewals": "oct_renewals_credit", "April Renewals": "apr_renewals_credit",
    "Nov Visit award": "nov_visit_credit", "May Visit award": "may_visit_credit",
    "Off. List On Time": "officer_list_on_time",
}
# Goals, then members or net growth, that each level takes (Toastmasters' DCP FAQ).
LEVELS = {"d_plus": (5, 20, 3), "select_plus": (7, 20, 5), "president_plus": (9, 20, None), "smedley": (10, 25, None)}
TIERS = ("distinguished", "select", "president", "smedley")


def number(text):
    return int(text or 0)


def read_exports():
    """({club number: its row from all three club exports}, the date they carry)."""
    clubs, dates = {}, set()
    for report in ("clubperformance", "divisionperformance", "districtperformance"):
        text = C.get(D.export_url(DISTRICT, C.current_program_year(), report))
        dates.add(csvmap._asof(text)[1])
        for row in csv.DictReader(io.StringIO(text)):
            club = row.get("Club Number") or row.get("Club") or ""
            if club.isdigit():
                clubs.setdefault(int(club), {}).update(row)
    if len(dates) > 1:
        sys.exit(f"Toastmasters' exports carry different dates: {sorted(dates)}")
    return clubs, dates.pop()


def record(as_of, scope, key, title, fields):
    return {
        "hs_name": f"{as_of} | TI Performance | {title}",
        OURS + "snapshot_key": f"{as_of}|{scope}|{key}",
        OURS + "scope": scope,
        OURS + "latest": "true",
        OURS + "source": f"Toastmasters dashboard exports dated {as_of}",
        TI + "as_of": as_of,
        TI + "program_year": C.current_program_year(),
    } | {name: str(value) for name, value in fields.items() if value != ""}


def club_record(as_of, club, row):
    fields = {TI + name: row[heading] for heading, name in (PROGRESS | PAYMENTS).items()}
    fields |= {TI + name: recorded(number(row[heading])) for heading, name in CREDITS.items()}
    fields |= {
        TI + "officer_list_on_time_count": row["Off. List On Time"],
        TI + "status": row["Club Status"].lower(),
        TI + "csp": "yes" if row["CSP"] == "Y" else "no",
        TI + "distinguished_status": csvmap.STATUS.get(row["Club Distinguished Status"], ""),
        TI + "charter_suspend_event": row["Charter Date/Suspend Date"].strip(),
        OURS + "club_number": club,
        OURS + "club_name": row["Club Name"],
        OURS + "division": row["Division"],
        OURS + "area": row["Area"].lstrip("0"),
    }
    return record(as_of, "club", club, f"CB-{club:08d} | {row['Club Name']}", fields)


def ready(row, goals, members, growth):
    """Whether a club would earn a level if the year ended today."""
    enough = number(row["Active Members"]) >= members or (growth and number(row["Net Growth"]) >= growth)
    return bool(enough) and number(row["Goals Met"]) >= goals and row["CSP"] == "Y"


def totals(rows):
    """What a division's or the district's clubs add up to."""
    running = [r for r in rows if r["Club Status"] in ("Active", "Low")]
    status = Counter(r["Club Status"] for r in rows)
    total = lambda clubs, heading: sum(number(r[heading]) for r in clubs)
    count = lambda heading, least: sum(number(r[heading]) >= least for r in running)
    return (
        {TI + name: total(running, heading) for heading, name in PROGRESS.items()}
        | {TI + name: total(rows, heading) for heading, name in PAYMENTS.items()}
        | {f"{OURS}provisional_{level}": sum(ready(r, *rule) for r in running) for level, rule in LEVELS.items()}
        | {
            OURS + "club_rows": len(rows),
            OURS + "active_low_clubs": len(running),
            OURS + "low_clubs": status["Low"],
            OURS + "ineligible_clubs": status["Ineligible"],
            OURS + "suspended_clubs": status["Suspended"],
            OURS + "csp_recorded": sum(r["CSP"] == "Y" for r in running),
            OURS + "train1_4plus": count("Off. Trained Round 1", 4),
            OURS + "train2_4plus": count("Off. Trained Round 2", 4),
            OURS + "dcp_goals5_plus": count("Goals Met", 5),
            OURS + "dcp_goals7_plus": count("Goals Met", 7),
            OURS + "dcp_goals9_plus": count("Goals Met", 9),
            OURS + "dcp_goals10": count("Goals Met", 10),
            OURS + "nov_visit_credit_count": total(rows, "Nov Visit award"),
            OURS + "may_visit_credit_count": total(rows, "May Visit award"),
        })


def division_record(as_of, division, rows):
    """Every club row repeats its division's own goals, so the first one has them."""
    row = rows[0]
    fields = totals(rows) | {
        OURS + "division": division,
        OURS + "paid_club_base": row["Division Club Base"],
        OURS + "paid_clubs": row["Total Paid Division Clubs"],
        OURS + "distinguished_clubs": row["Total Dist. Division Clubs"],
    }
    for tier, short in zip(TIERS, ("Dist.", "Select Dist.", "Pres. Dist.")):
        fields[f"{OURS}paid_goal_{tier}"] = row[f"Division Paid Club Goal for {short}"]
        fields[f"{OURS}dist_goal_{tier}"] = row[f"Division Dist. Club Goal for {short}"]
    return record(as_of, "division", division, f"Division {division}", fields)


def district_record(as_of, rows, goals):
    fields = totals(rows) | {
        OURS + "division": f"District {DISTRICT}",
        OURS + "paid_club_base": goals["paid"]["base"],
        OURS + "paid_clubs": goals["paid"]["now"],
        OURS + "distinguished_clubs": goals["dist"]["now"],
        OURS + "payment_base": goals["payments"]["base"],
    }
    for name, key in (("paid", "paid"), ("dist", "dist"), ("payment", "payments")):
        fields |= {f"{OURS}{name}_goal_{tier}": goal for tier, goal in zip(TIERS, goals[key]["goals"])}
    return record(as_of, "district", DISTRICT, f"District {DISTRICT}", fields)


def snapshots(clubs, goals, as_of):
    """Every record for one date: the district, its divisions, then its clubs."""
    divisions = {}
    for row in clubs.values():
        divisions.setdefault(row["Division"], []).append(row)
    return [district_record(as_of, list(clubs.values()), goals),
            *(division_record(as_of, name, rows) for name, rows in sorted(divisions.items())),
            *(club_record(as_of, club, row) for club, row in sorted(clubs.items()))]


def midnight(day):
    """A date as HubSpot's search takes it: milliseconds, not text."""
    return str(int(datetime.datetime.fromisoformat(f"{day}T00:00Z").timestamp() * 1000))


def search(key, *filters):
    """Every snapshot that passes all the (field, operator, value) filters."""
    query = {"limit": 200, "properties": [OURS + "snapshot_key"],
             "filterGroups": [{"filters": [{"propertyName": name, "operator": operator, "value": value}
                                           for name, operator, value in filters]}]}
    found = []
    while True:
        page = call(f"{PROJECTS}/search", key, query)
        found += page["results"]
        if "paging" not in page:
            return found
        query["after"] = page["paging"]["next"]["after"]


def saved_keys(key, as_of):
    """The snapshot keys HubSpot already has for this date."""
    return {r["properties"][OURS + "snapshot_key"] for r in search(key, (TI + "as_of", "EQ", midnight(as_of)))}


def send(key, action, inputs):
    for start in range(0, len(inputs), BATCH):
        answer = call(f"{PROJECTS}/batch/{action}", key, {"inputs": inputs[start:start + BATCH]})
        if answer.get("numErrors"):     # HubSpot answers 207, not an error, when only some fail
            sys.exit(f"HubSpot refused to {action} {answer['numErrors']} snapshots: {answer['errors'][0]['message']}")


def snapshot_place(key):
    """The pipeline and stage that hold the snapshots, by the names HubSpot shows."""
    pipelines = call(f"{API}/pipelines/2026-09/projects", key)["results"]
    pipeline = next(p for p in pipelines if p["label"] == PIPELINE)
    stage = next(s for s in pipeline["stages"] if s["label"] == STAGE)
    return {"hs_pipeline": pipeline["id"], "hs_pipeline_stage": stage["id"]}


def create_inputs(records, place, company_ids):
    """What HubSpot is sent: each record, a club's linked to its company if it has one."""
    link = [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": PROJECT_TO_COMPANY}]
    inputs = []
    for fields in records:
        company = company_ids.get(int(fields.get(OURS + "club_number", 0)))
        inputs.append({"properties": fields | place,
                       "associations": [{"to": {"id": company}, "types": link}] if company else []})
    return inputs


def add(key, records):
    company_ids = {int(c["properties"]["club_id"]): c["id"]
                   for c in companies(key, []) if c["properties"]["club_id"]}
    send(key, "create", create_inputs(records, snapshot_place(key), company_ids))


def unmark_older(key, as_of):
    """Only the newest date stays marked: reports filter on the mark, and two dates would add up."""
    older = search(key, (OURS + "latest", "EQ", "true"), (TI + "as_of", "LT", midnight(as_of)))
    send(key, "update", [{"id": r["id"], "properties": {OURS + "latest": ""}} for r in older])
    return len(older)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="add the snapshots to HubSpot")
    apply = parser.parse_args().apply

    clubs, as_of = read_exports()
    goals = D.district_goals(DISTRICT)
    if goals["asof_iso"] != as_of:
        sys.exit(f"The district page is dated {goals['asof_iso']}, the exports {as_of}")
    records = snapshots(clubs, goals, as_of)
    print(f"{as_of}: {len(records)} snapshots, {goals['paid']['now']} paid clubs, {goals['payments']['now']} payments")
    if not apply:
        return
    key = os.environ["HUBSPOT_SERVICE_KEY"]
    saved = saved_keys(key, as_of)
    new = [r for r in records if r[OURS + "snapshot_key"] not in saved]
    add(key, new)
    print(f"{len(new)} added, {len(records) - len(new)} already there, {unmark_older(key, as_of)} older ones unmarked")


if __name__ == "__main__":
    main()
