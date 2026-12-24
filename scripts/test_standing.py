"""Run directly: uv run scripts/test_standing.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import standing


def table(heads, *rows):
    tr = lambda tag, values: "<tr>" + "".join(f'<{tag} style="x">{v}</{tag}>' for v in values) + "</tr>"
    return "<table><thead>" + tr("th", heads) + "</thead>" + "".join(tr("td", r) for r in rows) + "</table>"


DUES = table(["Club", "Division", "Area", "Renewal Status", "Name", "Location"],
             ["872", "A", "11", "**Renewals not here**", "West", "x"],
             ["6676", "B", "20", "New Club - 08/01/2026", "Night &amp; Day", "x"],
             ["2651", "B", "21", "Verified complete - 09/14/2026", "Dale", "x"],
             ["99", "B", "21", "Ineligible - Minimum requirement not yet met", "Elm", "x"])
keep = standing.REPORTS[0][5]
assert standing.parse(DUES, "Renewal Status", keep) == [
    {"n": "00000872", "m": "West", "d": "A", "a": "11", "s": "Renewals not here"},
    {"n": "00006676", "m": "Night & Day", "d": "B", "a": "20", "s": "New Club - 08/01/2026"},
    {"n": "00000099", "m": "Elm", "d": "B", "a": "21",
     "s": "Ineligible - Minimum requirement not yet met"},
]
PLAN = table(["Club Number", "Division", "Area", "Submission Date", "Club Name"],
             ["872", "A", "11", "Not Submitted", "West"],
             ["6676", "B", "20", "August 9, 2026", "Night"])
assert [r["m"] for r in standing.parse(PLAN, "Submission Date", ("Not Submitted",))] == ["West"]
assert standing.parse("", "List Status", keep) == []
assert standing.parse("<html>Something went wrong</html>", "List Status", keep) is None
print("ok")
