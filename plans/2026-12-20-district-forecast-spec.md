# District Recognition Goals: Distinguished forecast

Draft 2026-12-20. Not yet approved.

## Intent
Replace "TBD" on the open year's **Distinguished Status** tab with the chance
the district finishes Distinguished or better, and say which goal is holding
it back. Leaders should see one band, one reason, and what it would take.

## What the backtest showed (why this design)
Reference model: `plans/forecast-reference/` (prototype, run against this repo
at commit 8271ede). 64 districts, test years 2023-24, 2024-25, 2025-26, each
forecast from the two years before it. Numbers: `backtest_expected.json`.

| Forecast as of | Yes/no right | Always "None" | Brier skill |
|---|---|---|---|
| Nov 30 | 83% | 72% | +38% |
| Dec 31 | 85% | 72% | +41% |
| Apr 30 | 89% | 72% | +61% |

- The yes/no chance is reliable and its percentages are honest (calibrated).
- **The exact level is not.** A district at 73% Distinguished-or-better can
  have "None" as its single most likely level, because the yes side is split
  over four levels. So the page never shows a predicted level.
- Status history alone (last year's level, past record) predicts nothing:
  65–68% yes/no, the same as "always None". It is not a feature.
- Paid clubs decides most outcomes (weakest link for about half of districts,
  42–54% of the forecast error).

## Design
- **When it shows:** the open year, from the first month-end report on or
  after `FIRST_MONTH` (default Dec 31; Nov 30 is the fallback if Adrian prefers,
  see Open decisions) through May 31. Before that the tab keeps "TBD". After
  June 30 the finished-year logic already shows the real level.
- **Status tab value:** a band and its range, never a bare percentage and never
  a level:

  | P(Distinguished or better) | Label |
  |---|---|
  | under 10% | Very unlikely (under 10%) |
  | 10–30% | Unlikely (10–30%) |
  | 30–70% | Toss-up (30–70%) |
  | 70–90% | Likely (70–90%) |
  | over 90% | Very likely (over 90%) |

  Boundaries go to the higher band (30% → Toss-up). Colour may tint the band
  (DESIGN.md "Status: three values"), but the words carry it (rule 5,
  contrast).
- **One line under the requirement row** (rule 1: at most twenty words), e.g.
  *Weakest link: paid clubs, 158 projected by June 30 against 175 for
  Distinguished.*
  The weakest link is the goal with the lowest chance of being met at
  Distinguished. If all three are projected at or above goal: *All three goals
  are on track for Distinguished.*
- **Disclosure** ("How this is worked out"), closed by default:
  1. Per goal: projected June 30 figure, Distinguished goal, chance that goal is
     met (band words, same table as above).
  2. Accuracy at this point in the year, from the backtest: "Forecasts made at
     the end of {month} were right {n}% of the time in 2023-24 to 2025-26."
  3. "A forecast from this site, not an official Toastmasters status. Based on
     the district's month-end reports and the two years before."
- **No forecast** when the district lacks two finished years, or the latest
  month-end report is missing: tab says *Not enough history for a forecast*
  (districts 201–231 until 2027-28), or keeps *TBD*.
- Translations for every new string (`_source.json` and the six languages).

## The model (port of the reference, same results)
All figures per district, as of month-end `m` of the open year `Y`, history
`Y-2` and `Y-1` only.

1. **Payments.** projected = payments now ÷ share, where share = 0.5 × the
   district's own mean share-collected-by-month-`m` over its two years + 0.5 ×
   its region's median for the same month (regions 1–14 from districts.json).
2. **Paid clubs.** projected = paid now + remaining charters + usual
   non-charter change. Charters = clubs first appearing in month-end club lists
   during the year. Established (both history years present): remaining =
   max(0, mean yearly charters ÷ that year's paid base × current paid base −
   charters so far). Otherwise: charters so far ÷ months elapsed × months left.
   Non-charter change = mean over history of (June paid − month-`m` paid −
   charters after `m`) ÷ paid base, × current base; regional mean when the
   district has no history.
3. **Distinguished clubs.** Every club at month `m`: F1 = recognised already, or
   ≥5 goals with ≥20 members or net growth ≥3; F2 = not F1, ≥3 goals, ≥13
   members; F3 = recognised at June 30 in either history year. Six profiles
   (F1+F3, F1, F2+F3, F2, F3, none). Chance per profile per region = share of
   history-year clubs with that profile at month `m` recognised by June 30,
   shrunk to the all-region rate with a 50-club prior. projected = sum of chances.
4. **Raw probability.** Backtest rows at the same month `m` give error ratios
   (actual ÷ projected) for all three figures together. Apply each row's three
   ratios to this district's projections; P(level ≥ L) = share of rows where
   all three meet level L's goals.
5. **Recalibration.** logit(P) = a + b·logit(raw) per month, fitted on the
   backtest rows (clip raw to 0.005–0.995; Newton with ridge 1e-3 toward
   a=0, b=1). Keep P(≥L) non-increasing in L. Live values for Nov 30 are
   a = 0.83, b = 0.86.
6. **Per-goal chance** for the disclosure = share of error rows where that goal
   alone is met (raw, not recalibrated).

Steps 4–5 need a backtest. It is done once per finished year in the Rebuild
history workflow and saved; the weekly refresh only applies it.

## Data
- `data/forecast_model.json` (committed, built by Rebuild history): per cutoff
  month: error-ratio rows `[paid, payments, dist]`, Platt `a, b`, accuracy
  figures for the disclosure; per month and region: club-profile chances and
  regional payment shares; the test years used.
- `docs/d/<id>/forecast.json` (committed, built weekly after build_all):
  `{"py", "asof_iso", "p": [P(≥D), P(≥S), P(≥P), P(≥Smedley)], "band",
  "goals": {"paid"|"payments"|"dist": {"proj", "goal", "p_met"}},
  "weakest", "accuracy_pct", "status": "ok"|"no_history"|"too_early"}`.
  Hashed by `stamp_assets.py` like `distyears.json`.
- **Fix first (2021-22):** the dashboard's archived June 30, 2022 district page
  reports far fewer Distinguished clubs than its own club list (528 vs 3,631
  across 60 districts; District 21: 9 vs ~47). Every later year matches
  exactly. In `build_distyears.py`, for a finished year whose June 30 `dist.now`
  differs from the count of clubs with a distinguished status in that June's
  club list, use the club-list count and record `"dist_source": "club list"`.
  The finished-year tab shows a one-line note when it is set. This changes six
  districts' 2021-22 status from None.

## Approaches
- **Precomputed model + weekly apply (chosen):** the backtest is slow (about a
  minute in the prototype) and only changes when a year finishes.
- Full backtest every week: simplest code, wasted minutes every run.
- Compute in the browser: would ship every district's club history to the page.

## Not in scope
- An all-districts forecast list or region page (possible later from the same
  forecast.json files).
- DSP, training and the other Y/N requirements (not modelled; the finished-year
  rule still applies after June 30).
- Better paid-club inputs (clubs at April renewal risk, charters in progress):
  a separate change; paid clubs is where the model loses most.

## Open decisions for Adrian
1. `FIRST_MONTH`: Dec 31 (recommended: 85% yes/no) or Nov 30 (83%).
2. Band words: as above, or plainer ("1 in 8 chance").
3. Ship the 2021-22 fix in this pull request or its own (recommended: own,
   first).
