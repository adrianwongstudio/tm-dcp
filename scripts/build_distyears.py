"""Every district's finished years: its recognition goals at each month end and
the requirements it had met -> docs/d/<id>/distyears.json.

Finished years do not change, so this runs with the history rebuild, not the
weekly refresh. The years are the ones the district's data.json holds.
"""
import os, sys, json, argparse, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import dashboards
import pool


def club_list_dist(district, py):
    """Clubs with a distinguished status in the year's June club list, or None."""
    rows = C.load_monthly(py, district).get(f"{py[-4:]}-06")
    return None if rows is None else sum(1 for r in rows if r[5])


def use_club_list(district, py, months):
    """Where June 30's district total disagrees with that June's club list, the
    club list wins (the archived 2021-22 page undercounts). True if swapped."""
    june = months[-1] if months else None
    if not june or not june["asof_iso"].endswith("-06-30"):
        return False
    count = club_list_dist(district, py)
    if count is None or count == june["dist"]["now"]:
        return False
    june["dist"]["now"] = count
    june["dist_source"] = "club list"
    return True


def build(district, years, old):
    """{program year: {"months", "reqs"}}. Months already in old are not asked
    for again, and requirements a fetch misses are kept from old."""
    out = {}
    today = C.today_local()
    for py in years:
        was = old.get(py, {})
        have = {g["asof_iso"]: g for g in was.get("months", [])}
        months = [have.get(day.isoformat()) or dashboards.district_goals_on(district, day, py)
                  for day in C.month_ends(py, today)]
        months = [g for g in months if g]
        use_club_list(district, py, months)
        out[py] = {
            "months": months,
            "reqs": dashboards.year_requirements(py).get(district) or was.get("reqs", {}),
        }
    return out


def read(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write(district):
    """One district's file. Returns (years, months with no figures)."""
    folder = C.p("docs", "d", district)
    years = read(os.path.join(folder, "data.json")).get("years", [])
    if not years:
        return 0, 0
    path = os.path.join(folder, "distyears.json")
    out = build(district, years, read(path))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"))
    return len(out), sum(12 - len(v["months"]) for v in out.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="district ids; default is all of them")
    args = ap.parse_args()
    ids = args.only or sorted(read(C.p("docs", "districts.json"))["districts"])
    # read each year's home page once, before the threads all ask for it
    for py in C.program_years():
        dashboards.year_requirements(py)
    counts, crashed = [], []
    for d, out, err in pool.run(ids, write):
        if err:
            crashed.append(d)
            print(f"  {d:>3}  crashed\n{err}", flush=True)
        else:
            counts.append(out)
    if crashed:
        sys.exit(f"crashed: {crashed}")
    years, missing = map(sum, zip(*counts))
    print(f"saved {years} district-years; {missing} month ends not on the dashboard")
    # A few gaps are the dashboard's own; a tenth of them is a broken run.
    if missing > years * 12 // 10:
        sys.exit("too many month ends came back empty")


if __name__ == "__main__":
    main()
