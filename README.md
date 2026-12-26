# Toastmasters Distinguished Status

Five years of Distinguished Club Program results, plus the year still running,
for every club in **all 162 districts Toastmasters has listed across that
window**: the 94 that exist today and the 68 dissolved in the 2026-27
realignment. You pick a district from the wordmark and see one at a time.

Published at **https://adrianwongstudio.github.io/tm-dcp/**

## What it produces

One page. `?d=<id>` selects a district. The selector in the wordmark navigates
there, and the site remembers the last district you chose.

    docs/
      index.html  styles.css           the page, one copy for every district
      app.js  js/*.js                  the script: app.js boots, js/ holds the
                                       modules (state, i18n, format and dom.js are
                                       the shared base the rest use;
                                       workbooks/ is the downloads: xlsx.js
                                       writes the file, the rest fill it;
                                       map/ is the map: canvas.js is the only
                                       one that talks to Leaflet; model/ is the
                                       club rules, tested without a browser)
      districts.json                   the region-grouped index, plus each
                                       district's content hashes
      d/<id>/data.json                 finished years
      d/<id>/live.json                 the open year, plus oct1: clubs under 12 members
                                       now or on October 1st (built by scripts/oct1.py)
      d/<id>/distyears.json            district goals at June 30, finished years
      d/<id>/forecast.json             chance of finishing Distinguished, weekly
      d/<id>/inyear.xlsx               the area-director workbook
      d/<id>/geo.json                  where each club meets, monthly
      d/<id>/coaches.json              pending club coaches, weekly
      d/<id>/standing.json             clubs to chase on dues, officer lists, plan; weekly
      api/v1/                          the public API, for other people's tools
      api/index.html, api/guide.js     the public guide to those files
      i18n/, i18n/api/                 translations of the board and of the guide
      vendor/                          Leaflet and its cluster layer

162 districts is about 35 MB in the repo, of which a visitor downloads one:
about 50 KB compressed for District 21.

## Built from the district's own export

The whole site comes from **one CSV per district-year**:

    https://dashboards.toastmasters.org/{py}/export.aspx?type=CSV&report=clubperformance~{district}~~~{py}
    https://dashboards.toastmasters.org/export.aspx?type=CSV&report=clubperformance~{district}~~~{py}   ← open year

A full historical build is `162 × 6 = 972` fetches and finishes in well under a
minute. The weekly one reuses the finished years on file and fetches only the
open year. The single-district site this grew out of scraped one club-report page
per club per month per year — 13,560 fetches for one district.

### Why the finished-year club counts moved

The old site built its club list from every club the district had held across
five years, and pulled each of them for every year. A club report page carries
a division and an area but **no district**, so nothing checked whether a club
was in the district in the year recorded. For
District 21's 2023-2024 that filed **82 clubs that were in other districts that
year**.

One example: *Absolutely Toasted* (01134527) is a D21 club today,
and its archived 2023-2024 report says Division B, Area 21. In D21's 2023-2024
alignment, Division B held areas 10–13 — area 21 was Division C. The club was
somewhere else that year. The district CSV is the district's own roster for
that year, and it correctly leaves the club out.

So this board shows **fewer clubs per finished year** than the old one: 109
rather than 196 for D21's 2023-2024. The division averages, the tallies and
the climbed/slipped lists move with them. Every club the two
share agrees on goals met and on division and area. A club is listed under the
district that held it **in that year**, and the footer says so.

### 162 districts, of which 94 still exist

The 2026-2027 realignment changed most of the map. Toastmasters listed 125–132
districts in each of the five finished years and lists **94** today: 68 were
dissolved into a new 200-series, and 30 of the current 94 are brand new.

So the district list is the **union of all six years**, not today's list. A
dissolved district keeps its five finished years, because they record what
those clubs did. Dissolved districts appear in the selector under *No longer a
district*, labelled with the last year they were listed. Their pages hide the
year in progress and say why.

Districts 201-231 have the opposite problem: an open year and no archive. Their
pages keep every section but show the open year alone, without the *Five-Year
Trajectory* or the finished-year tabs. *Who Climbed, and Who Slipped* still
works, from the years their clubs spent in other districts.

## Layout

    config.json  history window, timezone, site wording; nothing district-specific
    scripts/
      common.py           paths, config, program-year maths, dashboard access,
                          the district list and the month-end archive
      schedule.py         when the data is next due, for the page's update note
      dashboards.py       every dashboards.toastmasters.org address, and its parsing
      districts.py        the dashboard's district list -> docs/districts.json
      csvmap.py           a club performance CSV -> typed rows, matched by heading
      dcp.py              the DCP itself: twelve rows, ten goals, the calendar,
                          who climbed and who slipped
      build_district.py   one district -> data.json + live.json
      gen_inyear_xlsx.py  one district's live.json -> inyear.xlsx
      build_all.py        every district, four threads
      pool.py             one function over many districts, four threads at a time
      build_distyears.py  each district's finished years: goals and requirements
      forecast_model.py   back-test the forecast -> data/forecast_model.json, once a year
      forecast.py         apply it to each district's open year -> forecast.json, weekly
      forecast_data.py    the month-end goals and club lists the forecast reads
      forecast_proj.py    the three June 30 projections
      forecast_prob.py    from projections to the chance of each level
      forecast_log.py     keep each month end's first forecast -> data/forecast_log/<py>.json
      forecast_report.py  the logged forecasts against June 30 -> data/forecast_log/<py>-report.md
      clublocs.py         the only thing that talks to the Find a Club API
      coaches.py          every current district -> coaches.json, weekly
      build_geo.py        every current district -> geo.json, monthly
      standing.py         every current district -> standing.json, weekly
      build_monthly.py    every district's month-end report -> data/monthly, resumable
      export_ml_data.py   weekly, yearly and month-end club data -> one Excel workbook
      build_api.py        the built files under full field names -> docs/api/v1/
      api_clubs.py        the shape of each club file in the API
      api_district.py     the shape of each district file in the API
      hubspot.py          District 21's club results -> its HubSpot account, weekly
      hubspot_snapshots.py  District 21's dated snapshots for HubSpot's Trio dashboards, weekly
      goals_picture.py    District 21's goals card as a picture, shown in HubSpot, weekly
      crosslink.py        each club's other districts, and the scores it brought
      oct1.py             clubs under 12 members now or on October 1st, for live.json
      i18n_extract.py     every English string on the page, checked against docs/i18n/
      stamp_assets.py     content hashes onto the URLs index.html loads
      check_empty.py      refuses a run where too many districts came back empty
      check_fresh.py      fails a run if any district was not rebuilt by it
      test_*.py           plain scripts; run them directly, no pytest
    tests/                the browser, brand and club-rule tests
    tests/fixtures/       saved dashboard pages, both CSV shapes, the forecast backtest,
                          and District 21's goals for the browser tests
    docs/                 the published site

## It keeps itself current

**Refresh in-year data** runs every Sunday. It asks for 16:00 UTC and GitHub starts it
two to seven hours later, so the page promises 23:00 (`updates.time` in `config.json`).
It re-reads the district list, rebuilds every district and commits `docs/` and the
forecast log. It refuses to commit if the browser tests fail or more than a tenth of
districts come back with no clubs. Finished years do
not change, so it keeps the ones on file (`build_all.py --keep-history`) and fetches
them only for a district whose file is older than 15 August of this program year.

The same run then copies District 21's club results into the district's HubSpot
account (`scripts/hubspot.py`), using the repository secret `HUBSPOT_SERVICE_KEY`.
It fills only the TI fields on Chartered Clubs, matched by club number, and leaves
out the clubs in `SKIP`. Run it without `--apply` to see how much would change.

It also adds a dated snapshot of the district, each division and each club
(`scripts/hubspot_snapshots.py`), which HubSpot's three Trio dashboards read. The key
needs read and write access to projects for that. A date is never added twice, and
running it without `--apply` adds nothing. The newest date's records are marked
"Latest TI snapshot", which is what a report should filter on to stay current.

HubSpot's District Trio dashboard shows `docs/d/21/goals.png` from the live site. The run
redraws it (`scripts/goals_picture.py`), so that needs no key.

**Refresh club locations** runs on the 1st of each month. Where a club meets
changes on its own clock (a club charters, changes hall or closes) and the data
comes from a different system, so it has its own schedule.

**Rebuild history** runs on demand, plus once a year on 15 August, when the
year just closed has settled in the dashboard's archive. Run it by hand after changing
how finished years are read, or `history.years`: the weekly run will not pick that up.
It too refuses to commit if the browser tests fail.

The board keeps the last five finished years (`history.years` in `config.json`) and
moves on by itself on 1 July. Until 15 August the year just closed may be missing
from the archive; a build then leaves it out rather than failing.

All of these, and the month-end archive below, can be run by hand from the repo's Actions tab.

## Month-end archive

The dashboard keeps a stored report for every district at each month-end. Asked
with that date, it returns that month's report:

    https://dashboards.toastmasters.org/{py}/export.aspx?type=CSV&report=clubperformance~{district}~{MM/DD/YYYY}~{MM/DD/YYYY}~{py}

`scripts/build_monthly.py` saves each one to `data/monthly/<py>/<district>.json.gz`:
the twelve report rows, member base, members, Club Success Plan, status, division,
area and the official goals met. It starts at July 2021, skips months already
stored, and waits three days after month-end before asking. **Archive month-end
reports** (`archive-monthly.yml`) runs it on the 4th of each month.
`scripts/export_ml_data.py` writes the archive, the weekly snapshots and the
finished years into one workbook, `data/ml/dcp_club_data.xlsx`.

## Distinguished forecast

The open year's **Distinguished Status** tab shows the chance the district
finishes Distinguished or better, as a band and a percentage: *Toss-up · 64%*.
Each goal's bar shows its own chance, one line names the weakest goal, and *How
Distinguished prediction works* opens the figures behind it. The forecast runs
from the first month-end report on or after `FIRST_MONTH` (Sep 30, in
`scripts/forecast.py`) to May 31; outside that the tab reads *TBD*. Until a
month's club list is archived on the 4th, the month before stands.

A district created this year is marked *(estimate)*. It has no finished years, so its payments and paid
clubs are projected from its region, and each club's recognition is looked up
in whatever district held it. The back-test measures that case separately
(`accuracy_new_district`) by hiding each district's own history.

- `scripts/forecast_model.py` back-tests the forecast on every finished year
  with two years before it, and saves the error rows, recalibration and
  regional inputs to `data/forecast_model.json`. **Rebuild history** runs it
  once a year, after the year just closed is saved.
- `scripts/forecast.py` applies that model to each district's latest month-end
  report and writes `docs/d/<id>/forecast.json`. **Refresh in-year data** runs
  it weekly. The projections start from the month end, but are measured against
  the latest published goals, which Toastmasters revises during the year. A
  goal's chance is the share of past forecasts that met it, raised to the
  overall chance where that is higher. On the back-tested years this beat a
  separate recalibration of each goal (mean Brier 0.141 against 0.143 to 0.151).
- `scripts/forecast_log.py`, called by `forecast.py`, saves the first forecast
  made from each month end to `data/forecast_log/<py>.json` and never rewrites
  it, since `forecast.json` is replaced weekly. The log starts at Nov 30 2026.
- `scripts/forecast_report.py` compares that log with the June 30 results and
  writes `data/forecast_log/<py>-report.md`. **Rebuild history** runs it on
  15 August. It judges the three goals, not the other requirements, and lists
  districts that met the goals but missed one.

`test_forecast_model.py` checks the port against the prototype's own backtest
(`plans/forecast-reference/`, copied to `tests/fixtures/forecast/`). Once a new
year finishes the data has moved past it and the test skips.

## Where the clubs are

The club performance CSV carries no address, so the map is built from the
search behind Toastmasters' own **Find a Club**, which answers for a whole
district in one request and gives each club a latitude and longitude outright:

    https://www.toastmasters.org/api/sitecore/FindAClub/Search?advanced=1&latitude=1&longitude=1&district={district}

Nothing geocodes. The only third-party request a reader's page makes for the
map is the basemap, CARTO's Positron. CARTO requires a free key, which sits in
`docs/js/map/canvas.js` in the open because every reader's browser sends it. It is
credited beside OpenStreetMap in the corner because the licence requires it. Leaflet and its cluster layer are served from
`docs/vendor/`, for the same reason the fonts are.

A run replaces each current district's `geo.json` outright. That lets one
monthly pass handle both directions: a club chartered since last month appears
because the API now lists it, and a club that closed disappears because the API
no longer does. The run prints what moved and refuses itself if
more than a tenth of districts fail; a single district that answers with
nothing, or with most of its pins missing, keeps last month's file rather than
replacing it with a map full of holes.

A pin is the club's live DCP score in the board's own three colours, and a
cluster takes the colour of the worst club inside it, so zooming out never
turns a district's trouble green. A club with no published address has no pin.
The line under the map says how many, so a reader who counts pins does not
find the district short.

Dissolved districts are not fetched: they keep their five finished years, but
they have no clubs to put on a map.

## The public API

`scripts/build_api.py` republishes the site's data under `docs/api/v1/` with full
field names, as plain files with no server. `api_clubs.py` and `api_district.py` hold
the shape of each file, and `docs/api/index.html` is the public guide,
at https://adrianwongstudio.github.io/tm-dcp/api/. Change it when a field changes. All four data jobs
run it. Other people's tools read these files, so within v1 add fields but never
rename or remove one.

The month-end archive is about 1 million club-months, so its files are rows under one
list of columns rather than an object per club.

Coach names, and the emails, phone numbers and online meeting logins some clubs type
into their meeting details, are published as Toastmasters publishes them.

## Running it locally

Scripts resolve paths from this folder, so the working directory is free.

    uv run scripts/districts.py          # the district list
    uv run scripts/coaches.py            # club coaches, before the workbooks
    uv run scripts/standing.py           # dues, officer lists, success plan
    uv run scripts/build_all.py          # all 162, about a minute
    uv run scripts/build_all.py --only 21 57   # or just these
    uv run scripts/build_all.py --keep-history # the open year only, as the weekly run does
    uv run scripts/build_distyears.py    # district goals, finished years
    uv run scripts/forecast_model.py     # once per finished year, after build_distyears
    uv run scripts/forecast.py           # after build_all
    uv run scripts/forecast_report.py    # once per finished year, after build_distyears
    uv run scripts/crosslink.py          # after a full build, before stamping
    uv run scripts/build_api.py          # the public API files, after any of the above
    uv run scripts/build_geo.py          # where the clubs are; monthly, not weekly
    uv run scripts/build_geo.py --only 21
    uv run scripts/stamp_assets.py       # always last

    uv run scripts/test_dashboards.py    # the tests, each on its own
    uv run scripts/test_csvmap.py
    uv run scripts/test_reachability.py
    uv run scripts/test_build_district.py
    uv run scripts/test_build_live.py
    uv run scripts/test_build_api.py
    uv run scripts/test_clublocs.py
    uv run scripts/test_build_geo.py
    uv run scripts/test_check_empty.py
    uv run scripts/test_check_fresh.py
    uv run scripts/test_contact_csp.py
    uv run scripts/test_coaches.py
    uv run scripts/test_standing.py
    uv run scripts/test_distyears.py
    uv run scripts/test_forecast_model.py
    uv run scripts/test_forecast.py
    uv run scripts/test_forecast_log.py
    uv run scripts/test_pool.py
    uv run scripts/test_program_years.py
    uv run scripts/test_failed_fetches.py
    uv run scripts/test_schedule.py
    uv run scripts/test_crosslink.py
    uv run scripts/test_keep_history.py
    uv run scripts/test_i18n_extract.py
    uv run scripts/test_inyear_xlsx.py
    uv run scripts/i18n_extract.py --check   # translations complete

    node --test tests/model_test.mjs     # club logic, no browser

    uv run playwright install chromium   # once per machine
    uv run tests/browser_test.py         # the site in a real browser
    uv run tests/brand_test.py           # brand colours, fonts, contrast

`stamp_assets.py` copies the bar and contact dialog from `index.html` into
`api/index.html`, puts a content hash on each asset the two pages load, and
each district's data hash into `districts.json`. Pages caches every file for
ten minutes independently, so without it a browser can hold new markup beside a
stale `app.js`, which looks like a feature that shipped broken. Run it
after anything that rewrites `docs/`.

## What the site shows

The masthead carries five destinations: **Progress**, **Trends**,
**Divisions**, **Club list** and **Map**. On narrower screens they fold into one *Sections* button.
Contact, *Switch district*, the language picker and the theme toggle sit beside
them. On a phone the destinations and Contact fold into a menu, while the
district, language and theme controls stay on the bar.

The page opens with four shortcuts under *What do you need?*. Most sections
open with a short instruction and keep their caveats and definitions behind
**How to read this section**, a native `<details>` that works without JS.

In page order:

**District Distinguished Progress**: the year still running.

- *District Recognition Goals*: year tabs for the five finished years and the
  open one; the **Distinguished Status** tab (the forecast for the open year, the
  level reached for a finished one) beside the five other requirements; then a
  bar each for paid clubs, membership payments and Distinguished clubs, with the
  Distinguished, Select, President's and Smedley goals marked and a July to June
  table of totals and changes.
- *What Shuts Next*: the goal windows about to close, and how many clubs have
  not met each. A goal is unreachable once its window has shut. The officer
  training and administrative windows close mid-year, so a club can lose its
  chance at Distinguished long before June.
  The officer list is the exception: a club that elects once a year had to file
  by 30 June before the year began, so only clubs on the January report (those
  that elect twice a year) can still earn it, by 31 December.
- *Where the District Stands*: how many goals clubs have achieved so far.

**Dues Renewals**, **Club Officer Lists**, **Club Success Plan** and **At-Risk
Clubs**: the clubs to follow up with, each table with its own spreadsheet. See
*Clubs to chase* below.

**Where the Goals Are Going Missing**: goal completion across the district for
any year, and the *Five-Year Trajectory*.

**Distinguished Progress by Division, Area, Club**: pick a year, then open a
division for its areas and clubs, grouped as they were *in that year* and ranked
most goals to fewest.

**Clubs in the District**: every club for the chosen year, searchable, with its
ten goals, membership and five-year trace. *No Success Plan* filters to clubs
without a Club Success Plan. A plan is a prerequisite for every recognition
level, so a club without one counts as unable to reach Distinguished. Selecting a
club opens its full record, including YTD member retention, figured as LEO Board
does: base over base plus new members added this year.

**Who Climbed, and Who Slipped**: clubs that were under five goals and improved,
and clubs that were above five and fell back.

**Where the Clubs Are**: the map, with filters for division, membership and
online meetings, and a list of the clubs in view.

A dissolved district shows **No Longer a District** in place of the open-year
sections, and has no map.

## Club coaches

A yellow coach mark sits beside every club whose coach is `PENDING` on the
Club Coaches daily report, matched by club number; the club panel names each
coach and the begin date. It is today's coach, whichever year is on screen.
`coaches.py` saves the report in the Sunday refresh, since the page cannot read
it cross-origin. A district whose fetch fails keeps last week's file. Every
downloaded workbook carries the coach and begin date, so `coaches.py` runs before
`build_all.py`.

## Clubs to chase

Three tables sit above *At-Risk Clubs*. *Dues Renewals* is October dues (renewals not
here, new club, low, ineligible), *Club Officer Lists* is the July and January lists not here,
and *Club Success Plan* is the plans not submitted. `standing.py` saves them from the Toastmasters daily
reports in the Sunday refresh. April dues is left out until the April 2027
report opens; add its tableID to `REPORTS` then.

The reports answer in English and `standing.json` keeps each status as the
report wrote it, so `STATUS` in `docs/js/standing.js` maps those words onto
catalogue keys — until December 2026 the Status column was the one part of these
three tables that stayed English in every other language, because
`i18n_extract.py` cannot see a string that arrives in the data. That array is
named in the script's `ARRAYS`, which is what collects the keys. *New Club*
carries the charter date, which the report writes US-style (11/10/2026) and the
page now formats through the reader's locale. A status the map does not know is
shown as it arrived. The downloaded workbook keeps the report's own words, so a
sheet can be read beside the report it came from.

These three table titles are also workbook sheet names, as is *Fewer Than 12
Members* in `docs/js/smallclubs.js`, and Excel stops a sheet name at 31
characters. `i18n_extract.py --check` fails when a translation of one goes over,
listed in its `SHEET_KEYS` — keep that in step with `TABLES` in
`docs/js/standing.js` and the `buildXlsx` call in `docs/js/smallclubs.js`. The
margin is thin: French is already at 31 and 30 characters on the table titles.
`sheetName()` in `docs/js/workbooks/xlsx.js` is the backstop, capping every sheet
name at a word boundary and keeping the names unique so the file still opens.

The workbooks in `docs/js/workbooks/` keep English sheet names deliberately; see
DESIGN.md.

*At-Risk Clubs* was called *Clubs Not in Good Standing*, then *Clubs Below Eight
Members*, until December 2026. Policy 2.0, section 4 of Toastmasters' Policy and Protocol
settles good standing on dues, not on a head count: a club is "considered paid
and in good standing when its dues have been received by World Headquarters for
the current dues period for a minimum of eight (8) members—at least three (3) of
whom were members of the club during the previous renewal period." This table
never checks that.
The daily reports also measure deficient clubs against the start-of-year
membership base rather than a current count. So the old title claimed a status
this table only approximates; *Dues Renewals* above is the closer record.

The table lists every club with fewer than 12 members now; a club at 12 or more is
left off the table and its workbook, and so is one with no members. It carries
the current count and the 30 June membership base (headed *Base*, defined above
the table), both read from the live club record, beside the two October counts.
A base or October count under 12 is marked in red. The API's
`under_eight_on_october_1` keeps its own line of eight. Note that eight is not a charter threshold — Policy 2.0, section 2
requires 20 members to charter a club, and the stated consequence of unpaid dues
is suspension from active status, not loss of charter.

## A club that changed district

A club number survives a realignment; a district does not. **6,827 of 21,038
clubs** changed district for 2026-27, so a club's five finished years can sit
under one district and its year in progress under another. Mecon Communication
Club (00009639) has 2021-22 to 2025-26 in District 121 and 2026-27 in District
227.

`crosslink.py` surveys every district's files after a build and writes onto
each moved club the other districts holding it, and which years each one has.
The club drawer's year picker then shows those years as chips too, dashed and
marked with the district — `25–26 · D121`. Choosing one fetches that district's
documents and reads the year into the drawer that is already open: the board,
the wordmark and the URL stay where they were, because the drawer is the only
part of the page scoped to a club rather than a district. It works in both
directions: a dissolved district's clubs lead to where they are now, and a new
district's clubs lead back to their history.

It also writes the club's whole year record for the years this district has no
row for it, so the club table's trace shows a club's whole run rather than
four dashes and a number, and a club's own workbook carries five years of goal
detail whoever held it at the time. That table also carries the year still
running as its last column, so a club's run reads to today rather than to last
June. Those figures print lighter and underlined and name the district that
recorded them. **3,496 club-years, about 412 KB
across the board.**

For a district created this program year there is no archive to write onto, so
the pass builds its `clubs` list from the live roster with those records on it,
and puts the years they span in **`cyears`** rather than `years`.

The two fields differ in what reads them. `years` is what the board, its year pills, the
division averages, the goal gap and the five-year trajectory read, and leaving
it empty keeps every one of them on the single year the district has run.
`cyears` is read only by the two views that report on clubs rather than on a
district: the club table and *Who Climbed, and Who Slipped*.

`?c=<club number>` is a deep link on its own. Closing the drawer drops it.

## Downloads

Every download is a real workbook. `docs/d/<id>/inyear.xlsx` is one row per club
with the twelve goal counts, the area director's November and May visits,
membership, next deadline and Club Success Plan,
for an area director to open alongside a club officer. Each division header and
area card carries its own scoped download, and a club's panel exports just that
club. Filenames carry the district, so two districts' workbooks do not collide
in one downloads folder.

## Contact

A **Contact** button in the masthead opens a form — name, email, subject,
message and a spam check. The subject is sent prefixed with `site.contact_tag`
("DCP-Dashboard") to `site.contact_email`.

The site is static and cannot send mail itself, so delivery follows
`site.contact_endpoint`:

- **blank** (as now) — the message is handed to the sender's own mail client,
  pre-addressed with the tagged subject. No account or key needed.
- **set** — the form POSTs `{name, email, subject, message}` to that URL and
  the sender never leaves the page. Add the URL's origin to `connect-src` in
  `docs/index.html` too, or the browser blocks the POST;
  `scripts/test_contact_csp.py` fails until it is there.

The address is never published as text. The build encodes it into `data.json`
and the form decodes it only when a message is sent, so nothing in `docs/`
matches an email pattern. This hides the address from scrapers but does not
keep it secret. The POST body carries **no recipient**, because a
client-supplied `to` would let anyone who found the endpoint relay mail
through it.

## Notes

- Column headings change between program years: "Level 2s" became "Level 2s or
  EOM", "Level 4s, Level 5s, or DTM award" became "Level 4s, Path Completions,
  or DTM Awards", and closed years drop CSP and Net Growth entirely. Every
  column is matched by **normalised heading, never by position**.
- The export prints thirteen goal columns where the club report prints twelve
  rows: the report's single "Renewal dues on time" row is published as the
  October and April rounds, and the row's value is their sum. Reading
  positionally would put the April round where the officer list belongs.
- `Club Distinguished Status` is a one-letter code in the CSV where the page
  wants a label, and **the codes changed**. Through 2024-25 a ten-goal club was
  published as `P` alongside the nine-goal ones; from 2025-26 the export adds
  `M` for Smedley. An unmapped code falls through to a blank label, which reads
  as a club that earned nothing. `csvmap.UNKNOWN_STATUS` therefore collects
  anything unrecognised and the build prints it.
- The **Club Success Plan** column arrived in the closed-year export in
  2025-26; 2021-22 through 2024-25 do not have it. A blank means
  "that year did not publish it", not "this club had no plan", and the page
  says so. The export writes `Y`/`N`, where the old club report wrote a
  sentence — a test for `/Met/` is false for both, which flagged every club in
  every district as having no plan.
- The open year is **not** on the year-prefixed URL. It comes from the
  unprefixed `export.aspx`.
- The DCP report prints 12 goal rows but awards 10 goals: the two
  officer-training rows earn one between them, as do the two administrative
  rows.
- Divisions and areas are redrawn every July, so alignment is stored per year.
- District ids are **strings**. `F` and `U` are districts; `02` is not `2`.
- The monthly per-club series the old site collected is not reproduced here.
  Nothing on the page read it, because the five-year trace is built from the
  five year-end scores. The single-district repo still holds it.

**[DESIGN.md](DESIGN.md) is the full design reference**: every token in both
themes, the type scale, the metrics, each region's construction, the contrast
audit, and what adding a district costs. Read it before altering the layout,
and keep it in step with the stylesheet. The spec this was built from is
[`plans/2026-09-23-all-districts-spec.md`](plans/2026-09-23-all-districts-spec.md).
