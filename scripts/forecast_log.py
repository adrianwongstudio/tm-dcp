"""A record of every month-end forecast, kept because forecast.json is replaced
weekly -> data/forecast_log/<program year>.json, as {month end: {district: forecast}}.

A forecast is saved the first time it is made and never rewritten, so the
year-end report (forecast_report.py) judges what the site said at the time.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

FOLDER = C.p("data", "forecast_log")


def path(py, folder=FOLDER):
    return os.path.join(folder, f"{py}.json")


def load(py, folder=FOLDER):
    """{month end: {district: forecast}} for a program year, empty before its first."""
    if not os.path.exists(path(py, folder)):
        return {}
    with open(path(py, folder), encoding="utf-8") as fh:
        return json.load(fh)


def entry(doc):
    """What the log keeps of a forecast.json document."""
    goals = {k: {f: g[f] for f in ("proj", "goal", "p_met")} for k, g in doc["goals"].items()}
    return {"p": doc["p"], "own_history": doc["own_history"], "goals": goals}


def save(docs, folder=FOLDER):
    """Add each district's forecast to its year's log, unless that month end has one."""
    made = {d: doc for d, doc in docs.items() if doc["status"] == "ok"}
    for py in {doc["py"] for doc in made.values()}:
        log = load(py, folder)
        for d, doc in made.items():
            if doc["py"] == py:
                log.setdefault(doc["asof_iso"], {}).setdefault(d, entry(doc))
        os.makedirs(folder, exist_ok=True)
        with open(path(py, folder), "w", encoding="utf-8") as fh:
            json.dump(log, fh, separators=(",", ":"), sort_keys=True)
