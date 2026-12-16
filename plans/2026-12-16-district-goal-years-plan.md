# District goal years: plan

Spec: `2026-12-16-district-goal-years-spec.md`

1. `scripts/dashboards.py`: read the requirement columns by their headings, so
   2, 4 or 5 columns all parse (`ra` is "RA Mtgs"). Test in `test_dashboards.py`.
2. `scripts/build_distyears.py`: write `docs/d/<id>/distyears.json` for each
   year in that district's `data.json`; `stamp_assets.py` hashes it as `vy`;
   the Rebuild history workflow runs it. Test in `test_distyears.py`.
3. Page: year tabs and five requirement tabs in `districtgoals.js`, translations,
   browser test, DESIGN.md and README.md.
4. All checks, then show the page before the pull request.

Cases to hold: a year with no June 30 report (tab says so), a district with no
past years (no tabs), a requirement not published that year, a failed fetch
(keep the file already there).
