"""Clubs under 12 members now or on 1 October of this program year, with last year's count from whichever district held the club then.

The dashboard does not reflect the October renewals until mid-month (District
21's 2025 report still showed September's counts on 10/10 and the renewed
counts from 10/15), so a report dated 10/01 is stale. The count is read from the
10/20 report instead and shown as the 1 October count. Each district-year is
fetched once and kept in data/oct20/; a year whose 10/20 has not arrived yet is
skipped. A club with no members is
not running and is left out, as everywhere else on the site.
"""
import datetime, glob, gzip, json, os
import common as C
import csvmap
import dashboards
import pool

LIMIT = 12
DAY = 20


def _snap(py, district):
    """{club: (members, division, area)} from the 10/20 report of a program year."""
    p = C.p("data", "oct20", py, f"{district}.json.gz")
    if os.path.exists(p):
        return {n: tuple(v) for n, v in json.load(gzip.open(p, "rt", encoding="utf-8")).items()}
    day = datetime.date(int(py[:4]), 10, DAY)
    if C.today_local() <= day:
        return {}
    text = C.get(dashboards.export_url(district, py, day=day))
    if text is None:
        return {}
    rows, _, _ = csvmap.read(text)
    if not rows:
        return {}          # not kept, so an outage's empty report is asked for again
    out = {r["n"]: (r["md"], r["d"], r["a"]) for r in rows}
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with gzip.open(p, "wt", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"))
    return out


def fetch_year(py, ids):
    """Make sure every district's report for `py` is cached.

    A club that changed district has its last-year count in the old district's
    report, so the comparison needs every district, dissolved ones included.
    """
    errors = [f"{d}:\n{err}" for d, _, err in pool.run(ids, lambda d: _snap(py, d)) if err]
    if errors:
        raise RuntimeError("October snapshots failed for " + "\n".join(errors))


_INDEX = {}


def _members_by_club(py):
    """{club: members} across every cached district report of a program year."""
    if py not in _INDEX:
        out = {}
        for p in glob.glob(C.p("data", "oct20", py, "*.json.gz")):
            for n, v in json.load(gzip.open(p, "rt", encoding="utf-8")).items():
                out[n] = v[0]
        _INDEX[py] = out
    return _INDEX[py]


def _short(members):
    return bool(members) and members < LIMIT


def build(district, py, names, live):
    """The oct1 block: clubs short of LIMIT now or on 1 October, with [this year, last year] counts.

    None if this year's report could not be read, or is not out yet. Last
    year's count is found by club number in whichever district held the club
    then. `names` maps club number to club name; `live` is the open year's clubs.
    A club chartered since October has no count for this year.
    """
    y = int(py[:4])
    cur = _snap(py, district)
    if not cur:
        return None
    prev = _members_by_club(f"{y - 1}-{y}")
    now = {c["n"]: c["md"] for c in live}
    rows = {c["n"]: (None, c["d"], c["a"]) for c in live} | cur
    clubs = []
    for n, (members, d, a) in rows.items():
        if _short(members) or _short(now.get(n)):
            clubs.append({"n": n, "m": names.get(n, n), "d": d, "a": a,
                          "c": [members, prev.get(n)]})
    clubs.sort(key=lambda c: (c["c"][0] is None, c["c"][0] or 0, c["m"]))
    return {"years": [y, y - 1], "limit": LIMIT, "clubs": clubs}
