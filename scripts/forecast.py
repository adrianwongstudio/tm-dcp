"""Apply the saved forecast model to every district's open year ->
docs/d/<id>/forecast.json, and log it (forecast_log.py). Weekly, after build_all.py.

The chance the district finishes Distinguished or better, which goal holds it
back, and the figures behind both. A month end counts once its club list is
archived (the 4th); until then the month before stands. A district with neither
gets no file, and the page keeps its TBD.

    uv run scripts/forecast.py
"""
import os, sys, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import forecast_proj as P
import forecast_prob as F
import forecast_log
from forecast_data import Data, WithoutHistory, prev, read

FIRST_MONTH = 9   # the first month end that gets a forecast, and the first back-tested: Sep 30
BANDS = [(0.1, "very_unlikely"), (0.3, "unlikely"), (0.7, "toss_up"), (0.9, "likely")]
TIE_ORDER = ("dist", "payments", "paid")   # the reference's order when two goals are equally likely


def band(p):
    """Band of a chance; a boundary belongs to the higher band."""
    return next((name for edge, name in BANDS if p < edge), "very_likely")


def forecast_district(D, model, d, Y, month, latest=None):
    """{"p": [P(>=D), P(>=S), P(>=P), P(>=Smedley)], "goals", "weakest"} or None
    where the district has no month-end figures for that month. Measured against the
    goals in latest where given: Toastmasters revises them during the year."""
    c = model["cutoffs"][str(month)]
    proj = P.project(D, d, Y, month, c["chances"], c["pay_share"][D.region[d]])
    if not proj:
        return None
    cur = latest or proj["cur"]
    preds = [proj[F.PRED[k]] for k in F.KEYS]
    p = F.apply_platt(c["a"], c["b"], F.raw_probs(cur, preds, c["errors"]))
    met = F.goal_chances(cur, preds, c["errors"])
    # all three goals are needed, so none can be less likely than the whole
    goals = {k: {"proj": preds[i], "goal": cur[k]["goals"][0], "p_met": max(met[i], p[0])}
             for i, k in enumerate(F.KEYS)}
    return {"p": p, "goals": goals, "weakest": min(TIE_ORDER, key=lambda k: met[F.KEYS.index(k)])}


def expected_month_end(asof_iso):
    """The last month end on or before the refresh date."""
    day = datetime.date.fromisoformat(asof_iso)
    if (day + datetime.timedelta(days=1)).month != day.month:
        return day.isoformat()
    return (day.replace(day=1) - datetime.timedelta(days=1)).isoformat()


def latest_month_end(D, d, live):
    """(month number, ISO date) of the last month end, or the one before it, that has
    both the district's figures and its club list; None where neither does."""
    last = expected_month_end(live["asof_iso"])
    before = (datetime.date.fromisoformat(last).replace(day=1) - datetime.timedelta(days=1)).isoformat()
    reported = {m["asof_iso"] for m in live.get("distmonths") or []}
    for end in (last, before):
        if end in reported and end[:7] in D.clubs(d, live["py"]):
            return int(end[5:7]), end
    return None


def too_early(month):
    return P.months_elapsed(month) < P.months_elapsed(FIRST_MONTH)


def build(D, model, d, live):
    """One district's forecast.json document, or None for no file."""
    Y, latest = live["py"], latest_month_end(D, d, live)
    if not latest or model["history_years"] != [prev(Y, 2), prev(Y)]:
        return None
    month, asof = latest
    doc = {"py": Y, "asof_iso": asof}
    if too_early(month) or month == 6:
        return {**doc, "status": "too_early"}
    own = bool(D.jun(d, prev(Y)) and D.jun(d, prev(Y, 2)))
    f = forecast_district(D if own else WithoutHistory(D, d, Y), model, d, Y, month, live.get("distgoals"))
    goals = {k: {"proj": round(g["proj"], 1), "goal": g["goal"], "p_met": round(g["p_met"], 3),
                 "band": band(g["p_met"])} for k, g in f["goals"].items()}
    backtest = "accuracy" if own else "accuracy_new_district"
    acc = model["cutoffs"][str(month)][backtest]["yes_no_accuracy"]
    years = model["test_years"]
    return {**doc, "status": "ok", "p": [round(x, 3) for x in f["p"]], "band": band(f["p"][0]),
            "goals": goals, "weakest": f["weakest"], "own_history": own, "accuracy_pct": round(acc * 100),
            "accuracy_years": [years[0], years[-1]]}


def main():
    with open(C.p("data", "forecast_model.json"), encoding="utf-8") as fh:
        model = json.load(fh)
    D = Data()
    counts, docs = {}, {}
    for d in sorted(D.region):
        folder, live_path = C.p("docs", "d", d), C.p("docs", "d", d, "live.json")
        if not os.path.exists(live_path):
            continue
        doc = build(D, model, d, read(live_path))
        path = os.path.join(folder, "forecast.json")
        if doc is None and os.path.exists(path):
            os.remove(path)
        elif doc:
            docs[d] = doc
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, separators=(",", ":"))
        status = doc["status"] if doc else "none"
        counts[status] = counts.get(status, 0) + 1
    forecast_log.save(docs)
    print("forecasts:", ", ".join(f"{n} {s}" for s, n in sorted(counts.items())))


if __name__ == "__main__":
    main()
