"""Clubs behind on dues, officer lists or the success plan -> docs/d/<id>/standing.json.

Source: the Daily Reports on toastmasters.org, read at build time because the
page cannot read them cross-origin. A failed fetch keeps the previous file.
April dues is left out until the report for the coming April opens.

    uv run scripts/standing.py [--only 21 57]
"""
import os, re, sys, json, html, argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import dashboards
import pool

URL = ("https://www.toastmasters.org/api/sitecore/DistrictReports/GetDistrictReport"
       "?tableID={table}&district={district}&year=&sortBy=")

# table, tableID, month, years after the program year began, status heading, statuses kept
REPORTS = [
    ("dues", "0d56c054-0cd2-46ba-b3b1-3bf17221bd6c", 10, 0, "Renewal Status",
     ("Renewals not here", "New Club", "Low - Minimum requirement not yet met",
      "Ineligible - Minimum requirement not yet met")),
    ("officers", "68d834ff-90c1-40ae-a79e-c9270bd9919c", 7, 0, "List Status",
     ("List Not Here",)),
    ("officers", "43abeb51-40a6-4514-868a-d697d6481753", 1, 1, "List Status",
     ("List Not Here",)),
    ("plan", "99b20422-f82f-456b-8376-18d5ce1b70c5", 9, 0, "Submission Date",
     ("Not Submitted",)),
]


def cells(row, tag):
    return [html.unescape(c).strip()
            for c in re.findall(rf"<{tag}\b[^>]*>(.*?)</{tag}>", row, re.S)]


def parse(text, status_heading, keep):
    """[{n, m, d, a, s}] for the rows whose status starts with one of `keep`.

    A blank answer is a district with no rows. None means the answer was not
    the report at all.
    """
    if not text.strip():
        return []
    heads = cells(text, "th")
    if status_heading not in heads:
        return None
    out = []
    for row in re.findall(r"<tr\b.*?</tr>", text, re.S):
        values = cells(row, "td")
        if len(values) != len(heads):
            continue
        r = dict(zip(heads, values))
        status = r[status_heading].strip("*")
        if status.startswith(keep):
            out.append({"n": (r.get("Club") or r["Club Number"]).zfill(8),
                        "m": r.get("Name") or r["Club Name"],
                        "d": r["Division"], "a": r["Area"], "s": status})
    return out


def elects_twice(district):
    """Numbers of the clubs that elect officers twice a year: the January list report."""
    _, tid, _, _, heading, _ = REPORTS[2]
    text = C.get(URL.format(table=tid, district=district))
    rows = None if text is None else parse(text, heading, ("",))
    if rows is None:
        raise dashboards.FetchError(f"{district}: no January officer list report")
    return {r["n"] for r in rows}


def build(district):
    """Write one district's file. False if any report could not be read."""
    year = C.season_start()
    out = {"dues": [], "officers": [], "plan": []}
    for table, tid, month, later, heading, keep in REPORTS:
        text = C.get(URL.format(table=tid, district=district))
        rows = None if text is None else parse(text, heading, keep)
        if rows is None:
            return False
        out[table] += [{**r, "mo": month, "y": year + later} for r in rows]
    for rows in out.values():
        rows.sort(key=lambda r: (r["d"], r["a"], r["m"]))
    path = C.p("docs", "d", district, "standing.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"), ensure_ascii=False)
    print(f"  {district:>3}  " + ", ".join(f"{k} {len(v)}" for k, v in out.items()), flush=True)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="district ids; default is every current one")
    args = ap.parse_args()
    with open(C.p("docs", "districts.json"), encoding="utf-8") as fh:
        todo = args.only or [d for r in json.load(fh)["regions"] for d in r["d"]]
    bad, crashed = set(), []
    for d, ok, err in pool.run(todo, build):
        if err:
            crashed.append(d)
            print(f"  {d:>3}  crashed\n{err}", flush=True)
        if not ok:
            bad.add(d)
    failed = [d for d in todo if d in bad]
    print(f"standing: {len(todo) - len(failed)}/{len(todo)}; failed: {failed}")
    if len(failed) > max(1, len(todo) // 10):
        sys.exit("too many districts failed")
    if crashed:
        sys.exit(f"crashed: {crashed}")


if __name__ == "__main__":
    main()
