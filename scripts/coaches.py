"""Every current district's pending club coaches -> docs/d/<id>/coaches.json.

Source: the Club Coaches daily report on toastmasters.org. The page cannot read
it cross-origin, so it is saved here. A failed fetch keeps the previous file.

    uv run scripts/coaches.py [--only 21 57]
"""
import os, re, sys, json, html, argparse, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import pool

URL = ("https://www.toastmasters.org/api/sitecore/DistrictReports/GetDistrictReport"
       "?tableID=41955922-25ab-4a5a-8025-ebb7634f68bf&district={district}&year=&sortBy=")


def parse(text):
    """{club number: [[coach, begin date], ...]} for PENDING rows.

    A blank answer is a district with no coaches. None means the answer was not
    the report at all.
    """
    if not text.strip():
        return {}
    if 'id="club_coaches"' not in text:
        return None
    out = {}
    for row in re.findall(r"<tr\b.*?</tr>", text, re.S):
        cells = [html.unescape(c).strip()
                 for c in re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) != 6 or cells[5] != "PENDING":
            continue
        club, _, _, name, began, _ = cells
        began = datetime.datetime.strptime(began, "%m/%d/%Y").date().isoformat()
        out.setdefault(club.zfill(8), []).append([name, began])
    return out


def build(district):
    """Write one district's file. False if the report could not be read."""
    text = C.get(URL.format(district=district))
    clubs = None if text is None else parse(text)
    if clubs is None:
        return False
    path = C.p("docs", "d", district, "coaches.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(clubs, fh, separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    print(f"  {district:>3}  {len(clubs):3d} clubs with a coach", flush=True)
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
    print(f"coaches: {len(todo) - len(failed)}/{len(todo)}; failed: {failed}")
    if len(failed) > max(1, len(todo) // 10):
        sys.exit("too many districts failed")
    if crashed:
        sys.exit(f"crashed: {crashed}")


if __name__ == "__main__":
    main()
