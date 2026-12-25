"""Run directly: uv run scripts/test_hubspot_snapshots.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hubspot_snapshots as S

DIVISION = {"Division Club Base": "24", "Total Paid Division Clubs": "20", "Total Dist. Division Clubs": "0",
            **{f"Division {kind} Club Goal for {tier}": "25" for kind in ("Paid", "Dist.")
               for tier in ("Dist.", "Select Dist.", "Pres. Dist.")}}


def club(**changed):
    """A club's row from the three exports, every count zero unless changed."""
    zero = {heading: "0" for heading in (*S.PROGRESS, *S.PAYMENTS, *S.CREDITS)}
    return zero | DIVISION | {
        "Division": "J", "Area": "04", "Club Name": "Alpha", "Club Status": "Active", "CSP": "Y",
        "Club Distinguished Status": "", "Charter Date/Suspend Date": ""} | changed


# The membership rule differs by level: 20 members or +3 net growth, then +5,
# then 20 members with no growth route, then 25.
grew = club(**{"Active Members": "15", "Net Growth": "3", "Goals Met": "10"})
levels = lambda row: [S.ready(row, *rule) for rule in S.LEVELS.values()]
assert levels(grew) == [True, False, False, False]
assert levels(grew | {"Net Growth": "5"}) == [True, True, False, False]
assert levels(grew | {"Active Members": "20"}) == [True, True, True, False]
assert levels(grew | {"Active Members": "25"}) == [True, True, True, True]
assert levels(grew | {"Active Members": "25", "CSP": "N"}) == [False] * 4

got = S.club_record("2026-12-23", 4560, club(**{
    "Nov Visit award": "1", "Off. List On Time": "2", "Charter Date/Suspend Date": " Susp 09/30/26"}))
assert got["hs_name"] == "2026-12-23 | TI Performance | CB-00004560 | Alpha"
assert got["d21_perf_snapshot_key"] == "2026-12-23|club|4560"
assert got["d21_perf_area"] == "4"
assert (got["d21_ti_perf_nov_visit_credit"], got["d21_ti_perf_may_visit_credit"]) == ("recorded", "not_recorded")
assert (got["d21_ti_perf_officer_list_on_time"], got["d21_ti_perf_officer_list_on_time_count"]) == ("recorded", "2")
assert got["d21_ti_perf_charter_suspend_event"] == "Susp 09/30/26"
assert "d21_ti_perf_distinguished_status" not in got

# A suspended club's payments count toward the total; its members and goals do not.
clubs = {1: club(**{"Active Members": "20", "Goals Met": "5", "Total to Date": "30"}),
         2: club(**{"Active Members": "9", "Goals Met": "5", "Total to Date": "4", "Club Status": "Suspended"}),
         3: club(**{"Active Members": "10", "Club Status": "Low", "Division": "A"})}
goals = {"paid": {"base": 173, "now": 158, "goals": [175, 179, 182, 187]},
         "payments": {"base": 6406, "now": 3848, "goals": [6471, 6599, 6727, 6919]},
         "dist": {"base": 173, "now": 0, "goals": [78, 87, 96, 104]}}
records = S.snapshots(clubs, goals, "2026-12-23")
assert [r["d21_perf_scope"] for r in records] == ["district", "division", "division", "club", "club", "club"]
district, a, j = records[:3]
assert (district["d21_ti_perf_active_members"], district["d21_ti_perf_total_to_date"]) == ("30", "34")
assert (district["d21_perf_club_rows"], district["d21_perf_active_low_clubs"]) == ("3", "2")
assert (district["d21_perf_dcp_goals5_plus"], district["d21_perf_provisional_d_plus"]) == ("1", "1")
assert (district["d21_perf_payment_goal_smedley"], district["d21_perf_dist_goal_select"]) == ("6919", "87")
assert (a["d21_perf_division"], j["d21_perf_suspended_clubs"], j["d21_perf_paid_goal_president"]) == ("A", "1", "25")

inputs = S.create_inputs(records, {"hs_pipeline": "p", "hs_pipeline_stage": "s"}, {1: "900"})
assert [i["associations"][0]["to"]["id"] if i["associations"] else None for i in inputs] == [
    None, None, None, "900", None, None]
assert inputs[0]["properties"]["hs_pipeline_stage"] == "s"
assert all(i["properties"]["d21_perf_latest"] == "true" for i in inputs)
assert S.midnight("2026-12-23") == "1797984000000"

# Two pages of older marked snapshots: every one is unmarked, in batches of 100.
pages = [{"results": [{"id": str(n)} for n in range(150)], "paging": {"next": {"after": "150"}}},
         {"results": [{"id": "150"}]}]
sent = []


def fake_call(url, key, body):
    if url.endswith("/search"):
        return pages.pop(0)
    sent.append((url.rsplit("/", 1)[1], body["inputs"]))
    return {}


S.call = fake_call
assert S.unmark_older("key", "2026-12-24") == 151
assert [(action, len(batch)) for action, batch in sent] == [("update", 100), ("update", 51)]
assert sent[1][1][-1] == {"id": "150", "properties": {"d21_perf_latest": ""}}
print("ok")
