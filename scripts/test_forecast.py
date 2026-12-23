"""Tests for the weekly forecast file: what each district gets, and when it gets none."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import forecast as FC
import forecast_proj as P
from forecast_data import Data, WithoutHistory, read

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def live(d, upto="2026-11-30"):
    """The district's open-year file, as it stood at a month end."""
    doc = read(C.p("docs", "d", d, "live.json"))
    doc["distmonths"] = [m for m in doc["distmonths"] if m["asof_iso"] <= upto]
    doc["distgoals"] = max(doc["distmonths"], key=lambda m: m["asof_iso"], default=None)
    return doc


def main():
    model = read(C.p("data", "forecast_model.json"))
    D = Data()
    if max(D.finished) != "2025-2026" or "2026-11" not in D.dy["21"].get("2026-2027", {}):
        print("  skip  the data has moved past the Nov 30 2026-27 forecast")
        return

    for p, want in ((0.099, "very_unlikely"), (0.1, "unlikely"), (0.3, "toss_up"),
                    (0.7, "likely"), (0.9, "very_likely"), (1.0, "very_likely")):
        check(f"{p} is {want}", FC.band(p), want)

    early = live("21", "2026-08-31")
    early["asof_iso"] = "2026-09-06"
    check("before the first month a district has no forecast yet",
          FC.build(D, model, "21", early),
          {"py": "2026-2027", "asof_iso": "2026-08-31", "status": "too_early"})

    doc = FC.build(D, model, "21", live("21"))
    check("District 21 at Nov 30", (doc["status"], doc["band"], doc["weakest"], doc["p"][0]),
          ("ok", "unlikely", "paid", 0.134))
    check("its goals carry the figure, the goal and the chance",
          doc["goals"]["paid"], {"proj": 158.0, "goal": 175, "p_met": 0.134, "band": "unlikely"})
    check("the chance never rises with the level", doc["p"], sorted(doc["p"], reverse=True))
    check("the accuracy is the backtest's for that month", doc["accuracy_pct"], 83)

    clubs = D.cm["21"]["2026-2027"]
    held = clubs.pop("2026-11")
    check("the month's club list not archived yet, the month before stands",
          FC.build(D, model, "21", live("21"))["asof_iso"], "2026-10-31")
    clubs["2026-11"] = held

    new = FC.build(D, model, "227", live("227"))
    check("a district without two finished years is forecast too, and says so",
          (new["status"], new["own_history"], doc["own_history"]), ("ok", False, True))
    check("with the accuracy measured on districts whose history was hidden", new["accuracy_pct"],
          round(100 * model["cutoffs"]["11"]["accuracy_new_district"]["yes_no_accuracy"]))
    moved = [f for f in P.club_features(WithoutHistory(D, "227", "2026-2027"), "227", "2026-2027", 11) if f[3]]
    check("its clubs' recognition follows them from their old district", len(moved) > 0, True)
    check("every open district gets a forecast",
          [d for d in D.region if os.path.exists(C.p("docs", "d", d, "live.json"))
           and (FC.build(D, model, d, live(d)) or {}).get("status") != "ok"], [])
    raised = live("21")
    raised["distgoals"] = {**raised["distgoals"], "paid": {**raised["distgoals"]["paid"], "goals": [150, 160, 170, 180]}}
    moved_goal = FC.build(D, model, "21", raised)
    check("a goal Toastmasters revised since the month end is the one forecast against",
          (moved_goal["goals"]["paid"]["goal"], moved_goal["goals"]["paid"]["proj"], moved_goal["p"][0] > doc["p"][0]),
          (150, 158.0, True))
    made = {d: FC.build(D, model, d, live(d)) for d in ("21", "227", "46", "89")}
    check("no goal has a lower chance than all three together",
          [d for d, f in made.items() if min(g["p_met"] for g in f["goals"].values()) < f["p"][0]], [])
    check("the weakest link is still the goal least often met", (made["227"]["weakest"], made["46"]["weakest"]),
          ("paid", "dist"))
    check("no month-end report yet, no file", FC.build(D, model, "21", live("21", "2026-06-30")), None)
    late = live("21")
    late["asof_iso"] = "2027-01-10"
    check("the latest month end missing, the month before stands",
          FC.build(D, model, "21", late)["asof_iso"], "2026-11-30")
    late["asof_iso"] = "2027-02-07"
    check("two month ends missing, no file rather than a stale one",
          FC.build(D, model, "21", late), None)
    check("the refresh on a month end expects that month end",
          (FC.expected_month_end("2026-12-31"), FC.expected_month_end("2027-01-03")),
          ("2026-12-31", "2026-12-31"))
    old = live("21")
    old["py"] = "2027-2028"
    check("a year the model was not built for gets no file", FC.build(D, model, "21", old), None)

    print("FAILED" if FAILED else "OK")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
