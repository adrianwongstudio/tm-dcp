"""Tests for the forecast log and the year-end report made from it."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forecast_log as L
import forecast_report as R

FAILED = []


def check(label, got, want):
    if got == want:
        print(f"  pass  {label}")
    else:
        FAILED.append(label)
        print(f"  FAIL  {label}\n          got  {got}\n          want {want}")


def doc(p, asof="2026-11-30", own=True, status="ok"):
    """A forecast.json document giving every goal the same chance as the whole."""
    goals = {k: {"proj": 10.0, "goal": 9, "p_met": p, "band": "x"} for k in ("paid", "payments", "dist")}
    return {"py": "2026-2027", "asof_iso": asof, "status": status, "p": [p, 0, 0, 0], "band": "x",
            "goals": goals, "weakest": "paid", "own_history": own}


def june(paid, payments, dist):
    """A finished year's June 30 figures against goals of 10 at every level."""
    return {"asof_iso": "2027-06-30",
            **{k: {"now": n, "goals": [10, 20, 30, 40]} for k, n in
               (("paid", paid), ("payments", payments), ("dist", dist))}}


def test_log():
    with tempfile.TemporaryDirectory() as folder:
        L.save({"21": doc(0.13), "227": doc(0.68, own=False), "5": doc(0, status="too_early")}, folder)
        log = L.load("2026-2027", folder)
        check("each month end's forecasts are saved by district", sorted(log["2026-11-30"]), ["21", "227"])
        check("with the chances, the goals and whether it had history", log["2026-11-30"]["227"],
              {"p": [0.68, 0, 0, 0], "own_history": False,
               "goals": {k: {"proj": 10.0, "goal": 9, "p_met": 0.68} for k in ("paid", "payments", "dist")}})
        L.save({"21": doc(0.99), "30": doc(0.4)}, folder)
        log = L.load("2026-2027", folder)
        check("a later run never rewrites a saved forecast", log["2026-11-30"]["21"]["p"][0], 0.13)
        check("but adds a district that was missing", log["2026-11-30"]["30"]["p"][0], 0.4)
        L.save({"21": doc(0.2, "2026-12-31")}, folder)
        check("the next month end is added beside it", sorted(L.load("2026-2027", folder)),
              ["2026-11-30", "2026-12-31"])
        L.save({"21": doc(0, status="too_early")}, tempfile.mkdtemp(dir=folder))
        check("nothing to log, no file", [f for _, _, fs in os.walk(folder) for f in fs], ["2026-2027.json"])


def test_report():
    year = {"months": [june(10, 10, 10)], "reqs": {"dsp": True, "ra": False}}
    check("a result is the goals met and the requirements missed", R.result(year),
          {"met": {"paid": True, "payments": True, "dist": True}, "missed": ["ra"]})
    check("no June 30 report, no result", R.result({"months": [], "reqs": {}}), None)

    log = {"2026-11-30": {d: L.entry(doc(p, own=own)) for d, p, own in
                          (("1", 0.9, True), ("2", 0.8, True), ("3", 0.2, True), ("4", 0.6, False), ("5", 0.5, True))}}
    yes, no = {"paid": True, "payments": True, "dist": True}, {"paid": False, "payments": True, "dist": True}
    results = {"1": {"met": yes, "missed": []}, "2": {"met": no, "missed": []},
               "3": {"met": no, "missed": []}, "4": {"met": yes, "missed": ["ra"]}}
    rows = R.pair(log, results)
    check("a district with no June 30 result is left out", [r["d"] for r in rows], ["1", "2", "3", "4"])
    check("the score of a set of forecasts", {k: round(v, 4) for k, v in R.score(rows).items()},
          {"n": 4, "yes": 2, "right": 0.75, "always_no": 0.5, "brier": 0.2125})
    check("the chances said against how often it happened",
          [(b, n, round(said, 2), happened) for b, n, said, happened in R.bands(rows)],
          [("10–30%", 1, 0.2, 0.0), ("30–70%", 1, 0.6, 1.0), ("70–90%", 1, 0.8, 0.0), ("over 90%", 1, 0.9, 1.0)])
    text = R.report("2026-2027", log, results)
    check("the report lists each district's forecast beside its result",
          [line for line in text.splitlines() if line.startswith(("| 2 |", "| 4 (", "| 5 |"))],
          ["| 2 | 80% | No: missed paid clubs |", "| 4 (new) | 60% | Yes, but a requirement was missed: Region Advisor meetings |",
           "| 5 | 50% | No June 30 report |"])
    check("and splits out new districts", "| Nov 30 | New | 1 | 1 | 100% | 0% | 0.160 |" in text, True)


def main():
    test_log()
    test_report()
    print("FAILED" if FAILED else "OK")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
