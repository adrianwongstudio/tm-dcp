"""The forecast model reproduces the backtest the reference prototype produced
(tests/fixtures/forecast/backtest_expected.json, built against the repo data of
2026-12-20). Once a new year finishes the data has moved past it and the test
skips. If the numbers differ before then, find out why; do not widen the tolerances."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import forecast_model as M
import forecast as FC
from forecast_data import Data

FAILED = []


def check(label, ok, detail=""):
    print(f"  {'pass' if ok else 'FAIL'}  {label}{'' if ok else '  ' + str(detail)}")
    if not ok:
        FAILED.append(label)


def main():
    want = json.load(open(C.p("tests", "fixtures", "forecast", "backtest_expected.json")))
    D = Data()
    model, _ = M.build(D)
    if D.test_years() != ["2023-2024", "2024-2025", "2025-2026"]:
        print("  skip  the data has moved past the years the expected file was built on")
        return
    for month, label in M.CUTOFFS:
        got, exp = model["cutoffs"][str(month)]["accuracy"], want["by_cutoff"][label]
        for k in ("n", "yes_no_accuracy", "exact_level_accuracy_most_likely", "brier", "brier_skill"):
            check(f"{label} {k}", abs(got[k] - exp[k]) <= 0.005, (got[k], exp[k]))
    nov = model["cutoffs"]["11"]
    check("Nov 30 recalibration", abs(nov["a"] - 0.83) < 0.005 and abs(nov["b"] - 0.86) < 0.005, (nov["a"], nov["b"]))

    live = {d: FC.forecast_district(D, model, d, "2026-2027", 11) for d in want["live_2026_27_nov30"]}
    last = D.dy["21"]["2026-2027"]
    if max(last) != "2026-11":
        print("  skip  live 2026-27 forecasts: the open year has moved past Nov 30")
    else:
        for d, exp in want["live_2026_27_nov30"].items():
            f = live[d]
            ok = (abs(f["p"][0] - exp["p_dist_or_better"]) <= 0.005 and f["weakest"] == exp["weakest_link"]
                  and all(abs(f["goals"][k]["proj"] - exp[n]) <= 0.01 * exp[n] + 0.05
                          for k, n in (("paid", "paid_pred"), ("payments", "pay_pred"), ("dist", "dist_pred"))))
            check(f"District {d} Nov 30 2026-27", ok, (f["p"][0], exp))
    print("FAILED" if FAILED else "OK")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
