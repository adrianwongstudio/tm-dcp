"""Run directly: uv run scripts/test_hubspot.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dcp
import hubspot

LIVE = {"asof_iso": "2026-12-22", "py": "2026-2027"}
CLUB = {"n": "00005300", "v": [4, 2, 2, 2, 1, 1, 4, 2, 7, 3, 1, 0], "met": 8, "md": 24, "mb": 28,
        "ng": -4, "csp": "Y", "best": "Smedley", "status": "Low", "vis": [1, 0],
        "nd": "2027-02-28", "ndl": "Officers trained Nov-Feb"}

assert len(hubspot.ROWS) == len(dcp.ROW_NAMES)
assert hubspot.ROWS[dcp.ROW_NAMES.index("Renewal dues on time")] is None

got = hubspot.field_values(CLUB, LIVE, {"00005300": "Renewals not here"})
assert got["d21_ti_perf_level1"] == "4"
assert got["d21_ti_perf_officers_trained_r2"] == "3"
assert got["d21_ti_perf_net_growth"] == "-4"
assert got["d21_ti_perf_status"] == "low"
assert got["d21_ti_perf_officer_list_on_time"] == "not_recorded"
assert (got["d21_ti_perf_nov_visit_credit"], got["d21_ti_perf_may_visit_credit"]) == ("recorded", "not_recorded")
assert got["d21_ti_next_deadline"] == "2027-02-28 Officers trained Nov-Feb"
assert got["d21_ti_dues_status"] == "Renewals not here"
assert not any("dues_on_time" in name for name in got)

# A July file: no visits yet, a count the export left out, no success plan.
july = {k: v for k, v in CLUB.items() if k != "vis"} | {"md": None, "csp": "N", "best": None}
got = hubspot.field_values(july, LIVE, {})
assert "d21_ti_perf_active_members" not in got
assert got["d21_ti_perf_nov_visit_credit"] == "not_recorded"
assert got["d21_ti_highest_award_possible"] == "None - no success plan"
assert got["d21_ti_dues_status"] == "Not on the dues list"

built = {5300: {"goals": "8", "level": "4"}, 38: {"goals": "3"}, 2279512: {"goals": "7"}}
company = lambda i, number, **old: {"id": i, "properties": {"club_id": number, **old}}
assert hubspot.changes([
    company("1", "5300", goals="5", level="4"),     # one value moved
    company("2", "38", goals="3"),                  # nothing moved
    company("3", "2279512", goals="5"),             # skipped
    company("4", "999", goals="1"),                 # not in the district's report
    company("5", None),                             # added by hand, no number yet
], built) == ([{"id": "1", "properties": {"goals": "8"}}], 2)
print("ok")
