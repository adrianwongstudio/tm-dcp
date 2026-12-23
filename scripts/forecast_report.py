"""How the year's logged forecasts turned out: each one against the district's
June 30 result -> data/forecast_log/<program year>-report.md. Yearly, after
build_distyears.py has saved the year just closed.

    uv run scripts/forecast_report.py
"""
import os, sys, glob, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import forecast_log as L
from forecast_data import read

GOALS = {"paid": "paid clubs", "payments": "membership payments", "dist": "Distinguished clubs"}
REQUIREMENTS = {"dsp": "District Success Plan", "training": "District officer training",
                "mkt": "Marketing Plan", "comm": "Communication Plan", "ra": "Region Advisor meetings"}
BANDS = [(0.1, "under 10%"), (0.3, "10–30%"), (0.7, "30–70%"), (0.9, "70–90%"), (1.01, "over 90%")]


def result(year):
    """Which Distinguished goals a finished year met on June 30, and the
    requirements it missed; None without a June 30 report."""
    june = next((m for m in year["months"] if m["asof_iso"].endswith("-06-30")), None)
    if not june:
        return None
    return {"met": {k: june[k]["now"] >= june[k]["goals"][0] for k in GOALS},
            "missed": [k for k, done in year["reqs"].items() if done is False]}


def pair(log, results):
    """One row per logged forecast whose district has a result."""
    return [{"d": d, "asof": asof, "new": not f["own_history"], "p": f["p"][0], "yes": all(results[d]["met"].values()),
             "goals": {k: (f["goals"][k]["p_met"], results[d]["met"][k]) for k in GOALS}}
            for asof, made in sorted(log.items()) for d, f in made.items() if results.get(d)]


def score(rows):
    """Yes/no accuracy at 50%, what always saying no would score, and the Brier score."""
    n, yes = len(rows), sum(r["yes"] for r in rows)
    return {"n": n, "yes": yes, "right": sum((r["p"] >= 0.5) == r["yes"] for r in rows) / n,
            "always_no": 1 - yes / n, "brier": sum((r["p"] - r["yes"]) ** 2 for r in rows) / n}


def bands(rows):
    """(band, forecasts, average chance given, share that finished Distinguished)."""
    out, low = [], 0
    for high, name in BANDS:
        held = [r for r in rows if low <= r["p"] < high]
        low = high
        if held:
            out.append((name, len(held), sum(r["p"] for r in held) / len(held),
                        sum(r["yes"] for r in held) / len(held)))
    return out


def day(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%b} {d.day}"


def table(head, rows):
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *rows])


def outcome(res):
    if not res:
        return "No June 30 report"
    short = [GOALS[k] for k, met in res["met"].items() if not met]
    if short:
        return "No: missed " + ", ".join(short)
    return "Yes, but a requirement was missed: " + ", ".join(REQUIREMENTS[k] for k in res["missed"]) if res["missed"] else "Yes"


def by_month(log, rows):
    out = []
    for asof in sorted(log):
        for name, new in (("Established", False), ("New", True)):
            held = [r for r in rows if r["asof"] == asof and r["new"] == new]
            if held:
                s = score(held)
                out.append([day(asof), name, s["n"], s["yes"], f"{s['right']:.0%}", f"{s['always_no']:.0%}",
                            f"{s['brier']:.3f}"])
    return out


def by_goal(rows):
    out = []
    for k, name in GOALS.items():
        pairs = [r["goals"][k] for r in rows]
        out.append([name, f"{sum((p >= 0.5) == met for p, met in pairs) / len(pairs):.0%}",
                    f"{sum(p for p, _ in pairs) / len(pairs):.0%}", f"{sum(met for _, met in pairs) / len(pairs):.0%}"])
    return out


def by_district(log, results):
    new = {d for made in log.values() for d, f in made.items() if not f["own_history"]}
    districts = sorted({d for made in log.values() for d in made}, key=lambda d: (not d.isdigit(), d.zfill(4)))
    return [[f"{d} (new)" if d in new else d,
             *(f"{log[a][d]['p'][0]:.0%}" if d in log[a] else "" for a in sorted(log)), outcome(results.get(d))]
            for d in districts]


def report(py, log, results):
    rows = pair(log, results)
    return f"""# Forecast accuracy, {py}

Each month-end forecast as the site first made it, against June 30. "Yes" means
the district met all three Distinguished goals, which is what the forecast
predicts; it does not predict the other requirements. A forecast is right when it
gave 50% or more to a Yes, or less to a No.

## By month end

A lower Brier score is better: 0 is perfect, 0.25 is a coin toss. New districts had no
history of their own.

{table(["Month end", "Districts", "Forecasts", "Yes", "Right", "Always saying No", "Brier score"], by_month(log, rows))}

## Did the percentages hold up?

Every month end together. The last two columns should be close.

{table(["Chance given", "Forecasts", "Average chance", "Finished Yes"],
       [[b, n, f"{said:.0%}", f"{happened:.0%}"] for b, n, said, happened in bands(rows)])}

## By goal

{table(["Goal", "Right", "Average chance", "Met"], by_goal(rows))}

## Every district

{table(["District", *(day(a) for a in sorted(log)), "June 30"], by_district(log, results))}
"""


def results_for(py):
    """{district: result} for every district that has the finished year."""
    out = {}
    for path in glob.glob(C.p("docs", "d", "*", "distyears.json")):
        year = read(path).get(py)
        if year:
            out[os.path.basename(os.path.dirname(path))] = result(year)
    return out


def main():
    for path in sorted(glob.glob(os.path.join(L.FOLDER, "*.json"))):
        py = os.path.basename(path)[:-5]
        log, results = L.load(py), results_for(py)
        if not pair(log, results):
            print(f"{py}: no June 30 results yet")
            continue
        with open(os.path.join(L.FOLDER, f"{py}-report.md"), "w", encoding="utf-8") as fh:
            fh.write(report(py, log, results))
        print(f"{py}: report saved")


if __name__ == "__main__":
    main()
