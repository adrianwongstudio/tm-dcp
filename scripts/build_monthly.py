"""Archive every club's month-end DCP report, for every district, five years back.

The dashboard serves a stored report per month-end when asked with that date:

    .../export.aspx?type=CSV&report=clubperformance~{district}~{MM/DD/YYYY}~{MM/DD/YYYY}~{py}

Writes data/monthly/<py>/<district>.json.gz as {"YYYY-MM": [[club, [12 rows],
member_base, members, csp, status, division, area, goals_met], ...]}. Resumable: a month
already stored is not fetched again. A month is only fetched once it has been
over for MIN_AGE_DAYS, so the report has been published.

    uv run scripts/build_monthly.py                  # all districts, all months
    uv run scripts/build_monthly.py --only 21 --years 2025-2026
"""
import argparse, calendar, datetime, gzip, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import csvmap
import pool

MIN_AGE_DAYS = 3


def month_ends(py, today):
    """Month-end dates of a program year that are old enough to be published."""
    out = []
    for m, y in C.months_of(py):
        end = datetime.date(y, m, calendar.monthrange(y, m)[1])
        if (today - end).days >= MIN_AGE_DAYS:
            out.append(end)
    return out


def url(district, py, end):
    stem = (f"{C.BASE}/export.aspx" if py == C.current_program_year()
            else f"{C.BASE}/{py}/export.aspx")
    d = end.strftime("%m/%d/%Y")
    return f"{stem}?type=CSV&report=clubperformance~{district}~{d}~{d}~{py}"


def slim(rows):
    return [[r["n"], r["goals"], r["mb"], r["md"], r["csp"], r["st"], r["d"], r["a"], r["met"]] for r in rows]


def save(py, district, doc):
    p = C.monthly_path(py, district)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with gzip.open(p, "wt", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"), sort_keys=True)


def build(district, py, today, current):
    """Fetch the months of one district-year not yet stored. Returns (new, failed).

    `current` is the districts that exist today. An empty report counts as failed,
    and is asked for again, where the district should have clubs: it exists in the
    open year, or has them in another month of a closed one. Anywhere else empty
    is the answer.
    """
    doc = C.load_monthly(py, district)
    new = failed = 0
    for end in month_ends(py, today):
        key = end.strftime("%Y-%m")
        if key in doc:
            continue
        text = C.get(url(district, py, end))
        if text is None:
            failed += 1
            continue
        rows, _, _ = csvmap.read(text)
        exists = py == C.current_program_year(today) and district in current
        if not rows and (exists or any(doc.values())):
            failed += 1
            continue
        doc[key] = slim(rows)
        new += 1
    if new:
        save(py, district, doc)
    return new, failed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="district ids")
    ap.add_argument("--years", nargs="*", help="program years, e.g. 2025-2026")
    args = ap.parse_args()

    index, ids = C.districts_from_index()
    current = {d for r in index["regions"] for d in r["d"]}
    years = args.years or C.program_years() + [C.current_program_year()]
    work = [(d, py) for d in args.only or ids for py in years]
    today, tally = C.today_local(), {"new": 0, "failed": 0}
    for (d, py), out, err in pool.run(work, lambda w: build(*w, today, current)):
        if err:
            # a crash used to end its thread quietly and leave the run green
            print(f"  {d:>3} {py}: crashed\n{err}", flush=True)
            out = (0, 1)
        new, failed = out
        tally["new"] += new
        tally["failed"] += failed
        if new or failed:
            print(f"  {d:>3} {py}: {new} months stored, {failed} failed", flush=True)
    print(f"stored {tally['new']} district-months, {tally['failed']} failed")
    if tally["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
