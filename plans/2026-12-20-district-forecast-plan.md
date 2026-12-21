# District forecast: plan

Spec: `2026-12-20-district-forecast-spec.md`
Reference: `plans/forecast-reference/` (`model.py`, `prob.py`,
`backtest_expected.json`). Port it; do not import it from the scripts.

1. **2021-22 fix (own pull request first).** `scripts/build_distyears.py`: when
   a finished year's June 30 `dist.now` differs from the club-list count
   (`data/monthly/<py>/<id>.json.gz`, June rows with a non-empty status), store
   the club-list count and `"dist_source": "club list"`. Test in
   `test_distyears.py`: a fixture where they differ, one where they match (no
   key written). Rebuild, then check: 2021-22 total 3,631 across the 60
   districts; 2022-23 onward unchanged. Page: one-line note on that year's tab
   when `dist_source` is set; translations.
2. **Model build.** `scripts/forecast_model.py` ports reference steps 1–5 and
   writes `data/forecast_model.json`. Factor the three projections into
   functions shared with step 3. Test in `test_forecast_model.py` against
   `backtest_expected.json`: yes/no accuracy, exact-level accuracy and Brier
   for every cutoff within ±0.005; District 21's Nov 30 2026-27 forecast:
   P(≥D) 0.134 ± 0.005, weakest link paid, projections 158.0 / 6,940 / 75.1
   (±1%). If the numbers differ, find out why before changing tolerances.
3. **Weekly apply.** `scripts/forecast.py` reads `forecast_model.json`, each
   district's `live.json`, `distyears.json` and club month-ends, and writes
   `docs/d/<id>/forecast.json`. `stamp_assets.py` hashes it. Add to
   `refresh-inyear.yml` after `build_all.py` and to `rebuild-history.yml`
   after `build_distyears.py` (rebuild the model there first). Test in
   `test_forecast.py`: `ok`, `no_history` (a 200-series district),
   `too_early` (latest month-end before `FIRST_MONTH`), a missing month-end.
4. **Page.** `docs/js/districtgoals.js`: load `forecast.json`; for the open
   year put the band in place of `T('TBD')` in `drawReqs`; the weakest-link
   line under the requirement row; the disclosure with the per-goal table,
   accuracy line and the not-official line. Styles in `styles.css` from
   existing tokens; band words always visible, colour never alone (DESIGN.md
   rules 3 and 5, both themes). Translations: `_source.json` and the six
   language files.
5. **Docs.** DESIGN.md "District recognition goals": the forecast band, line
   and disclosure. README.md: the two new files and where they are built.
6. **Checks, then show.** `uv run scripts/stamp_assets.py`, each
   `uv run scripts/test_*.py`, `uv run tests/browser_test.py` (add: band shows
   for the open year, TBD before `FIRST_MONTH`, no-history message, finished
   year unchanged), `uv run tests/brand_test.py`. Show District 21 and one
   high-chance district (130 or 94) in both themes before the pull request.

Cases to hold: a district with no `live.json` month-ends yet; a realigned
district whose base changed between history years (scale by base, as the
reference does); a region with few clubs in a profile (shrinkage handles it);
P exactly on a band boundary; a district at every goal already (Very likely,
all on track); the open year rolling over on July 1 (forecast.json for the old
year must not show).
