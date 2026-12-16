# District Recognition Goals: past years

Approved 2026-12-16.

## Intent
Show where the district stood in each of the five finished years, beside the
year still running, the way a club's year chips do.

## Design
- Year tabs at the top of the District Recognition Goals card: five finished
  years and the open one. The open year is selected by default.
- Requirement row: DSP, Training, Mkt Plan, Comm Plan, RA Mtgs.
- The requirement row starts with "Distinguished Status": for a finished year the
  highest level all three goals met (None, Distinguished, Select, President's or
  Smedley; None if a requirement was not completed); "TBD" for the open year
  until there is a prediction.
- A finished year shows the requirements and the three goal bars as at June 30,
  each with its July to June table of totals and changes (added at review). A
  month the dashboard holds no report for is blank.
- A requirement the dashboard did not publish that year says "Not tracked", not
  "Not yet". Mkt Plan and Comm Plan start in 2025-26. RA Mtgs is published for
  2025-26 only; for the open year it says "Not published yet".
- Y/N marks come from each year's final home page; goal figures are June 30's.

## Data
`docs/d/<id>/distyears.json`, committed, one per district with finished years:
`{"<py>": {"months": [{asof_iso, paid, payments, dist}], "reqs": {key: bool}}}`.
`reqs` holds only the keys that year published. Fetched once; the Rebuild
history workflow keeps it current.

## Approaches
- A separate file per district (chosen): finished years never change, so the
  weekly run does not touch them.
- Inside data.json: one request fewer, but mixes a second source into the club
  build and rewrites a large file to change a small one.
- Fetched by the page: not possible, the dashboard does not allow cross-origin
  reads.
