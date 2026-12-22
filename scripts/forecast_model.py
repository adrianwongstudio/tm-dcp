"""Build the forecast model: back-test the projections on every finished year that
has two years of history, then save what the weekly apply needs ->
data/forecast_model.json. Run with the history rebuild, once per finished year.

    uv run scripts/forecast_model.py
"""
import os, sys, json, argparse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from forecast_data import Data, WithoutHistory, prev
import forecast_proj as P
import forecast_prob as F

CUTOFFS = [(9, "Sep 30"), (10, "Oct 31"), (11, "Nov 30"), (12, "Dec 31"), (1, "Jan 31"),
           (2, "Feb 28"), (3, "Mar 31"), (4, "Apr 30"), (5, "May 31")]
PATH = C.p("data", "forecast_model.json")


def level(fig, cur):
    """The highest level whose three goals all the figures meet (0 for none)."""
    met = [L + 1 for L in range(4) if all(fig[k] >= cur[k]["goals"][L] for k in F.KEYS)]
    return max(met, default=0)


def backtest(D, Y, month, new=False):
    """One row per district: the projections made at the month end, and what happened.
    With new, each district is projected as if it had no history of its own."""
    train = [prev(Y, 2), prev(Y, 1)]
    chances = P.club_chances(D, train, month)
    shares = {reg: P.region_pay_share(D, reg, train, month) for reg in set(D.region.values())}
    rows = []
    for d in sorted(D.dy, key=lambda x: (len(x), x)):
        j = D.jun(d, Y)
        seen = WithoutHistory(D, d, Y) if new else D
        proj = j and P.project(seen, d, Y, month, chances, shares[D.region[d]], train)
        if not proj:
            continue
        act = {k: j[k]["now"] for k in F.KEYS}
        rows.append({**proj, "d": d, "year": Y, "month": month, "act": act, "actual_lvl": level(act, j)})
    return rows


def raw(r, pool):
    return F.raw_probs(r["cur"], [r[F.PRED[k]] for k in F.KEYS], pool)


def leave_one_year_out(rows, years, targets=None):
    """p_raw and p_ge on every target (the rows themselves by default), recalibrated
    by a fit to the rows that never saw that target's year."""
    for Y in years:
        fitted = []
        for Z in years:
            if Z != Y:
                pool = [F.ratios(r) for r in rows if r["year"] not in (Y, Z)]
                fitted += [{"p_raw": raw(r, pool), "actual_lvl": r["actual_lvl"]}
                           for r in rows if r["year"] == Z]
        a, b = F.fit_platt(*F.stack(fitted))
        pool = [F.ratios(r) for r in rows if r["year"] != Y]
        for r in targets or rows:
            if r["year"] == Y:
                r["p_raw"] = raw(r, pool)
                r["p_ge"] = F.apply_platt(a, b, r["p_raw"])


def most_likely(ge):
    """The single most likely level (0 to 4) from P(level >= L). Not shown on the site."""
    exact = [1 - ge[0]] + [ge[L] - (ge[L + 1] if L < 3 else 0) for L in range(4)]
    return max(range(5), key=lambda L: exact[L])


def accuracy(rows):
    """What the disclosure and the backtest check report for one month end."""
    y = np.array([r["actual_lvl"] >= 1 for r in rows], float)
    p = np.array([r["p_ge"][0] for r in rows])
    base = np.array([np.mean([x["actual_lvl"] >= 1 for x in rows if x["year"] != r["year"]]) for r in rows])
    brier, brier_base = float(np.mean((p - y) ** 2)), float(np.mean((base - y) ** 2))
    years = sorted({r["year"] for r in rows})
    return {"n": len(rows), "yes_no_accuracy": float(np.mean((p >= 0.5) == y)),
            "exact_level_accuracy_most_likely": float(np.mean([most_likely(r["p_ge"]) == r["actual_lvl"] for r in rows])),
            "always_none": float(1 - y.mean()), "brier": brier, "brier_base_rate": brier_base,
            "brier_skill": 1 - brier / brier_base,
            "by_year_yes_no": {Y: float(np.mean([(r["p_ge"][0] >= 0.5) == (r["actual_lvl"] >= 1)
                                                  for r in rows if r["year"] == Y])) for Y in years}}


def open_year_inputs(D, train, month):
    """What the open year's forecast needs from its two finished years before it:
    each region's club chances and payment share at the month end."""
    return {"chances": P.club_chances(D, train, month),
            "pay_share": {reg: P.region_pay_share(D, reg, train, month) for reg in set(D.region.values())}}


def build(D):
    """The model document, and the backtest rows it came from."""
    years = D.test_years()
    history = sorted(D.finished)[-2:]
    out = {"test_years": years, "history_years": history, "cutoffs": {}}
    all_rows = {}
    for month, label in CUTOFFS:
        rows = [r for Y in years for r in backtest(D, Y, month)]
        leave_one_year_out(rows, years)
        new = [r for Y in years for r in backtest(D, Y, month, new=True)]
        leave_one_year_out(rows, years, new)
        a, b = F.fit_platt(*F.stack(rows))
        out["cutoffs"][str(month)] = {
            "label": label, "a": a, "b": b, "accuracy": accuracy(rows),
            "accuracy_new_district": accuracy(new),
            "errors": [[round(x, 5) for x in F.ratios(r)] for r in rows],
            **open_year_inputs(D, history, month)}
        all_rows[month] = rows
    return out, all_rows


def main():
    argparse.ArgumentParser().parse_args()
    model, _ = build(Data())
    with open(PATH, "w", encoding="utf-8") as fh:
        json.dump(model, fh, separators=(",", ":"))
    print(f"saved {PATH}")


if __name__ == "__main__":
    main()
