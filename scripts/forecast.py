"""Apply the saved forecast model to every district's open year ->
docs/d/<id>/forecast.json. Weekly, after build_all.py.

The chance the district finishes Distinguished or better, which goal holds it
back, and the figures behind both. A district with no month-end report to go on,
or whose club list for that month is not archived yet, gets no file, and the
page keeps its TBD.

    uv run scripts/forecast.py
"""
import os, sys, json, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import forecast_proj as P
import forecast_prob as F
from forecast_data import Data, prev, mkey, read

FIRST_MONTH = 12   # the first month end that gets a forecast: Dec 31
BANDS = [(0.1, "very_unlikely"), (0.3, "unlikely"), (0.7, "toss_up"), (0.9, "likely")]
TIE_ORDER = ("dist", "payments", "paid")   # the reference's order when two goals are equally likely


def band(p):
    """Band of a chance; a boundary belongs to the higher band."""
    return next((name for edge, name in BANDS if p < edge), "very_likely")


def forecast_district(D, model, d, Y, month):
    """{"p": [P(>=D), P(>=S), P(>=P), P(>=Smedley)], "goals", "weakest"} or None
    where the district has no month-end figures for that month."""
    c = model["cutoffs"][str(month)]
    proj = P.project(D, d, Y, month, c["chances"], c["pay_share"][D.region[d]])
    if not proj:
        return None
    preds = [proj[F.PRED[k]] for k in F.KEYS]
    p = F.apply_platt(c["a"], c["b"], F.raw_probs(proj["cur"], preds, c["errors"]))
    met = F.goal_chances(proj["cur"], preds, c["errors"])
    goals = {k: {"proj": preds[i], "goal": proj["cur"][k]["goals"][0], "p_met": met[i]}
             for i, k in enumerate(F.KEYS)}
    return {"p": p, "goals": goals, "weakest": min(TIE_ORDER, key=lambda k: goals[k]["p_met"])}


def expected_month_end(asof_iso):
    """The last month end on or before the refresh date."""
    day = datetime.date.fromisoformat(asof_iso)
    if (day + datetime.timedelta(days=1)).month != day.month:
        return day.isoformat()
    return (day.replace(day=1) - datetime.timedelta(days=1)).isoformat()


def latest_month_end(live):
    """(month number, ISO date) of the open year's newest month-end report, or
    None where there is none, or where the last one is missing so the newest is stale."""
    ends = sorted(m["asof_iso"] for m in live.get("distmonths") or [])
    if not ends or ends[-1] != expected_month_end(live["asof_iso"]):
        return None
    return int(ends[-1][5:7]), ends[-1]


def too_early(month):
    return P.months_elapsed(month) < P.months_elapsed(FIRST_MONTH)


def build(D, model, d, live):
    """One district's forecast.json document, or None for no file."""
    Y, latest = live["py"], latest_month_end(live)
    if not latest or model["history_years"] != [prev(Y, 2), prev(Y)]:
        return None
    month, asof = latest
    doc = {"py": Y, "asof_iso": asof}
    if not (D.jun(d, prev(Y)) and D.jun(d, prev(Y, 2))):
        return {**doc, "status": "no_history"}
    if too_early(month) or month == 6:
        return {**doc, "status": "too_early"}
    # The club lists are archived on the 4th; until that month's is in, the
    # Distinguished clubs projection would count no clubs at all.
    if mkey(Y, month) not in D.clubs(d, Y):
        return None
    f = forecast_district(D, model, d, Y, month)
    if not f:
        return None
    goals = {k: {"proj": round(g["proj"], 1), "goal": g["goal"], "p_met": round(g["p_met"], 3),
                 "band": band(g["p_met"])} for k, g in f["goals"].items()}
    acc = model["cutoffs"][str(month)]["accuracy"]["yes_no_accuracy"]
    years = model["test_years"]
    return {**doc, "status": "ok", "p": [round(x, 3) for x in f["p"]], "band": band(f["p"][0]),
            "goals": goals, "weakest": f["weakest"], "accuracy_pct": round(acc * 100),
            "accuracy_years": [years[0], years[-1]]}


def main():
    with open(C.p("data", "forecast_model.json"), encoding="utf-8") as fh:
        model = json.load(fh)
    D = Data()
    counts = {}
    for d in sorted(D.region):
        folder, live_path = C.p("docs", "d", d), C.p("docs", "d", d, "live.json")
        if not os.path.exists(live_path):
            continue
        doc = build(D, model, d, read(live_path))
        path = os.path.join(folder, "forecast.json")
        if doc is None and os.path.exists(path):
            os.remove(path)
        elif doc:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, separators=(",", ":"))
        status = doc["status"] if doc else "none"
        counts[status] = counts.get(status, 0) + 1
    print("forecasts:", ", ".join(f"{n} {s}" for s, n in sorted(counts.items())))


if __name__ == "__main__":
    main()
