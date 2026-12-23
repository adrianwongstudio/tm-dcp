"""Link a club to itself across districts.

A club number is stable; a district is not. The 2026-2027 realignment moved
**6,823 of 20,868 clubs** into a different district, so a club's five finished
years can sit under one district and its year in progress under another — the
same club, looking like two unrelated ones because every view on this board is
scoped to a district.

This pass reads every district's files, works out which districts hold each
club in which years, and writes that back onto the club records that need it
as `o`: the other districts holding this club, and the years each one has.
Only a club that actually moved carries the key, so the cost is a few KB in
the districts that were realigned and nothing anywhere else.

It also writes `ay`: the club's whole year record for the years this district
has no row for it, keyed the same way a `y` entry is, plus `x` for the district
that recorded it. A club's DCP record is the club's, not the district's, so a
club that transferred in should not read as four blank years and a number on a
page about that club, and a club-level report should carry five years of goal
detail whoever happened to hold the club at the time.

Scoped on purpose: only views about a club use it. The board, the division
averages, the goal gap and the movement lists all stay on the years the
district really had, because those are claims about a district and this is not.
3,496 club-years across the whole board, about 414 KB in total.

Runs after build_all.py and before stamp_assets.py, because it rewrites the
files whose hashes that script takes.
"""
import os, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import dcp


def _districts():
    root = C.p("docs", "d")
    if not os.path.isdir(root):
        sys.exit("no docs/d — run scripts/build_all.py first")
    return sorted(d for d in os.listdir(root)
                  if os.path.isdir(os.path.join(root, d)))


def _load(did, name):
    path = C.p("docs", "d", did, name)
    if not os.path.exists(path):
        return None, path
    with open(path, encoding="utf-8") as fh:
        return json.load(fh), path


def survey(dids):
    """{club number: {district: {program years}}} across the whole board."""
    where = collections.defaultdict(lambda: collections.defaultdict(set))
    for did in dids:
        hist, _ = _load(did, "data.json")
        if hist:
            for c in hist["clubs"]:
                where[c["n"]][did].update(c["y"].keys())
        live, _ = _load(did, "live.json")
        if live:
            for c in live["clubs"]:
                where[c["n"]][did].add(live["py"])
    return where


def _save(doc, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))


def elsewhere(where, club, did):
    """[[district, [years, newest first]]] for every OTHER district, the
    district holding the club most recently first. Empty if it never moved."""
    out = [[d, sorted(ys, reverse=True)] for d, ys in where[club].items() if d != did]
    return sorted(out, key=lambda r: r[1][0], reverse=True)


def missing_years(hist, where, did):
    """{club: {year: the district holding it}} for the years this one has no row for."""
    want = {}
    for c in hist["clubs"]:
        o = elsewhere(where, c["n"], did)
        for y in hist["years"]:
            # newest district first, so the one that held the club most
            # recently owns a year more than one of them has
            src = next((d for d, ys in o if y in ys), None)
            if src and y not in c["y"]:
                want.setdefault(c["n"], {})[y] = src
    return want


def newcomer_years(live, finished):
    """The same for a district with no archive: every finished year its clubs
    have anywhere."""
    want = {}
    for c in live["clubs"]:
        for src, ys in c.get("o") or []:
            for y in ys:
                if y in finished and y not in want.get(c["n"], {}):
                    want.setdefault(c["n"], {})[y] = src
    return want


def fetch_records(plan):
    """{(source, club, year): record} for everything `plan` ({district: want}) asks for,
    each marked with the district it came from. Reads each source file once, and
    only what is wanted is kept."""
    needs = collections.defaultdict(set)
    for want in plan.values():
        for n, years in want.items():
            for y, src in years.items():
                needs[src].add((n, y))
    out = {}
    for src, pairs in needs.items():
        doc, _ = _load(src, "data.json")
        years_of = {c["n"]: c["y"] for c in doc["clubs"]}
        for n, y in pairs:
            rec = years_of.get(n, {}).get(y)
            if rec:
                out[src, n, y] = dict(rec, x=src)
    return out


def brought(want, records, club):
    """{year: record} a club carries from other districts."""
    return {y: records[src, club, y] for y, src in want.get(club, {}).items()
            if (src, club, y) in records}


def _set(club, key, value):
    if value:
        club[key] = value
    else:
        club.pop(key, None)


def link(dids, where):
    """Write `o` and `ay` onto the clubs of every district."""
    plan = {}
    for did in dids:
        hist, _ = _load(did, "data.json")
        if hist:
            plan[did] = missing_years(hist, where, did)
    records = fetch_records(plan)

    touched = carried = 0
    for did in dids:
        for name in ("data.json", "live.json"):
            doc, path = _load(did, name)
            if not doc:
                continue
            want = plan.get(did, {}) if name == "data.json" else {}
            for c in doc["clubs"]:
                _set(c, "o", elsewhere(where, c["n"], did))
                _set(c, "ay", brought(want, records, c["n"]))
                touched += "o" in c
                carried += len(c.get("ay", {}))
            _save(doc, path)
    print(f"  wrote {touched} cross-district club links "
          f"and {carried} year records a club brought with it")


def newcomer_clubs(live, want, records):
    """The archive rows of a district with no archive: its clubs, each holding
    only the years other districts recorded."""
    clubs = []
    for c in sorted(live["clubs"], key=lambda c: c["m"].lower()):
        away = brought(want, records, c["n"])
        if not away:
            continue
        rec = {"n": c["n"], "m": c["m"], "d": c.get("d") or "\u2014",
               "a": c.get("a") or "\u2014", "y": {}, "ay": away}
        _set(rec, "o", c.get("o"))
        clubs.append(rec)
    return clubs


def fill_new_districts(dids):
    """Give the districts created this program year their clubs' records.

    These have no archive of their own, so `clubs` is empty and every section
    built on a club's record came up blank. Their clubs are not new, though:
    147 of District 227's 154 have a record under whichever district held
    them. Those records go in, under `ay` so each one prints as another
    district's, and `cyears` says which years they span.

    `years` stays empty, and that is the whole point. It is what the board,
    its pills, the division averages, the goal gap and the trajectory read,
    so all of them stay on the single year this district has actually run.
    `cyears` is read only by the two views that are about clubs rather than
    about a district: the club table and the movement lists.
    """
    finished = set(C.program_years())
    plan = {}
    for did in dids:
        hist, _ = _load(did, "data.json")
        live, _ = _load(did, "live.json")
        if hist and not hist.get("years") and live:
            plan[did] = newcomer_years(live, finished)
    records = fetch_records(plan)

    built = 0
    for did, want in plan.items():
        hist, path = _load(did, "data.json")
        live, _ = _load(did, "live.json")
        clubs = newcomer_clubs(live, want, records)
        if not clubs:
            continue
        years = sorted({y for c in clubs for y in c["ay"]})
        # the movement lists compare one year against the next, and read `y`
        climbed, slipped = dcp.transitions([dict(c, y=c["ay"]) for c in clubs], years)
        hist.update(clubs=clubs, cyears=years, imp=climbed, dec=slipped)
        _save(hist, path)
        built += 1
        print(f"  {did:>3}  {len(clubs)} clubs, {len(years)} years their clubs bring, "
              f"{len(climbed)} climbed / {len(slipped)} slipped")
    print(f"  filled {built} districts created this program year")


def main():
    dids = _districts()
    where = survey(dids)
    moved = sum(len(d) > 1 for d in where.values())
    print(f"  {len(where)} clubs, {moved} in more than one district")
    link(dids, where)
    fill_new_districts(dids)


if __name__ == "__main__":
    main()
