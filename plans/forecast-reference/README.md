# Forecast reference (prototype)

The model the spec describes, as it was backtested. Reference only: port it
into `scripts/`, don't import it.

- `model.py`: data loading and the three projections (payments, paid clubs,
  distinguished clubs) for every month Sep–May of each test year.
- `prob.py`: error-ratio probabilities and the leave-one-year-out recalibration.
- `backtest_expected.json`: the numbers the port must reproduce, per cutoff
  and per district for the live 2026-27 Nov 30 forecast.

Run from the repo root (about a minute):

    uv run python plans/forecast-reference/prob.py

`TM_DCP_REPO` overrides the repo path. Built against commit 8271ede
(2026-12-20). The 2021-22 fix in plan step 1 does not change these numbers:
the model takes club recognition from the club lists, not the district total.
