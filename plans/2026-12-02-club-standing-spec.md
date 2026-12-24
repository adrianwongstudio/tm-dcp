# Dues, officer list and success plan tables

**Intent.** List the clubs to chase, in every current district.

**Data.** The same district-report endpoint as the club coaches, one tableID per report.
- October dues: `Renewals not here`, `New Club`, `Low - Minimum requirement not yet met`, `Ineligible - Minimum requirement not yet met`.
- July and January officer lists: `List Not Here`.
- Club Success Plan: `Not Submitted`.

April dues is hidden for now: the report still shows April 2026. Add its tableID back in
`scripts/standing.py` when the April 2027 report opens. `Ineligible` is not listed.
Years are labelled from the program year (Oct and Jul its first year, Jan its second).

**Output.** `scripts/standing.py` writes `docs/d/<id>/standing.json` in the Sunday refresh.
A failed fetch keeps the previous file.

**UI.** Three tables above Clubs Not in Good Standing: Dues Renewals and Club Officer Lists
(club, division, area, month, status), Club Success Plan (club, division, area, status).
Selecting a club opens its record; each table has a spreadsheet download.

**Approaches.** (A, chosen) weekly build-time file. (B) daily job: fresher, one more workflow.
(C) browser fetches live: blocked cross-origin.
