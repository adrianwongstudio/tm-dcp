# Club coaches

**Intent.** Show which clubs have a coach, in every district.

**Data.** `GET https://www.toastmasters.org/api/sitecore/DistrictReports/GetDistrictReport?tableID=41955922-25ab-4a5a-8025-ebb7634f68bf&district=<id>&year=&sortBy=`
returns an HTML table (Club, Club Name, Code, Name, Begin Date, Status).
Keep `PENDING` rows only. Pad club numbers to eight digits. A club may have several coaches.
A blank answer means no coaches; a failed fetch keeps the previous file.

**Output.** `scripts/coaches.py` writes `docs/d/<id>/coaches.json`, run by the Sunday refresh.

**UI.** Coach icon (user's drawing, white areas yellow, black outlines) beside every club name:
good standing table, area cards, climbed/slipped, club table, map list and popup, club panel.
The panel lists each coach's name and begin date. Shown in past-year views too (current coach).
Spreadsheets unchanged.

**Approaches.** (A, chosen) weekly build-time file, like the map data. (B) separate daily job:
fresher, one more workflow. (C) browser fetches live: blocked cross-origin.
