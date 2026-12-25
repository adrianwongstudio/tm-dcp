"""Build one district's two JSON files from the dashboard's CSV exports.

One fetch per district-year. The district's own export is the authority on
which clubs were in the district that year — a club report page carries a
division and an area but no district, which is how the earlier scrape came to
file clubs under a district they were not in.
"""
import os, sys, json, base64, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import csvmap
import dashboards
import dcp
import oct1
import schedule
import standing



def _site_for_publishing():
    """The site config as the page receives it.

    Two things are not published as written. The contact address is encoded
    rather than plain — harvesters crawl static files for anything matching an
    email pattern, and this is not secrecy, since anyone reading the code can
    undo it, but it keeps the address out of a regex. And the update schedule
    arrives already resolved to a single UTC instant, because the page's job
    with it is to say that moment in the reader's own timezone, not to work out
    when the next Sunday is.
    """
    out = dict(C.CONFIG.get("site", {}))
    addr = out.pop("contact_email", "")
    if addr:
        out["contact_email_enc"] = base64.b64encode(addr[::-1].encode()).decode()
    out["update_cadence"] = C.UPDATES.get("cadence", "")
    out["update_weekday"] = C.UPDATES.get("weekday", "")
    out["next_update"], out["update_every"] = schedule.next_update()
    return out


def _year_record(row):
    """One club's year, as the page reads it.

    The Club Success Plan was an open-year field only until 2025-2026, when the
    export began publishing it for the closed year too. Hardcoding it empty —
    which the spec called for on the evidence of 2023-2024 — now throws away a
    real column, so it is carried through and the page decides what a blank
    means: a year that did not publish it, rather than a club without a plan.
    """
    return {"f": row["met"], "st": row["st"], "mb": row["mb"], "md": row["md"],
            "g": row["goals"], "csp": row["csp"], "d": row["d"], "a": row["a"]}


def build_history(district, fetch=dashboards.club_performance, today=None):
    """The data.json document for one district's finished years."""
    per_year, names, got_years = {}, {}, []
    for py in C.program_years(today):
        try:
            text, _ = fetch(district, py)
        except dashboards.FetchError:
            if not C.archive_may_lag(py, today):
                raise
            print(f"  {district:>3}  {py} is not in the archive yet", flush=True)
            continue
        rows, _asof, _iso = csvmap.read(text)
        if not rows:
            continue                       # a district younger than this year
        got_years.append(py)
        for r in rows:
            per_year.setdefault(r["n"], {})[py] = _year_record(r)
            names[r["n"]] = r["m"]         # the most recent year wins

    clubs = []
    for cid in sorted(per_year, key=lambda c: names[c].lower()):
        ys = per_year[cid]
        latest = ys[max(ys, key=lambda p: got_years.index(p))]
        clubs.append({"n": cid, "m": names[cid],
                      "d": latest["d"], "a": latest["a"], "y": ys})

    climbed, slipped = dcp.transitions(clubs, got_years)
    return {
        "years": got_years,
        "goals": dcp.ROW_NAMES,
        "clubs": clubs,
        "imp": climbed,
        "dec": slipped,
        "district": C.district_name(district),
        "district_id": district,
        "site": _site_for_publishing(),
        "generated": C.today_local().isoformat(),
        "source": f"dashboards.toastmasters.org — {C.district_name(district)}",
    }


def build_live(district, fetch=dashboards.club_performance, today=None,
               elects_twice=standing.elects_twice):
    """The live.json document: where the district stands in the open year."""
    today = today or C.today_local()
    season = C.season_start(today)
    py = f"{season}-{season + 1}"
    end = datetime.date(season + 1, 6, 30)
    win = dcp.windows(season)

    text, _ = fetch(district, py)
    rows, asof, asof_iso = csvmap.read(text)

    twice = elects_twice(district) if rows else set()

    out = []
    for r in rows:
        vals = r["goals"]
        st, why = dcp.goal_states(vals, win, today, end, r["n"] in twice)
        hdr = r["met"]
        # A club chartered mid-window has its training goal waived, so the
        # dashboard can credit a goal the rows say is unmet. Trust the header.
        if hdr is not None and sum(x == "m" for x in st) < hdr and st[8] != "m":
            st[8], why[8] = "m", "credited (club chartered mid-window)"
        met = sum(x == "m" for x in st)
        ceil = met + sum(x == "o" for x in st)
        if hdr is not None and met != hdr:
            met, ceil = hdr, max(ceil, hdr)

        ng = r["ng"]
        if ng is None and r["mb"] is not None and r["md"] is not None:
            ng = r["md"] - r["mb"]
        member_levels = [n for _, n in dcp.LEVELS if dcp.membership_met(n, r["md"], ng)]
        # no Success Plan, no recognition, however many goals are open
        blocked = ceil < dcp.DISTINGUISHED or r["csp"] == "N"
        out.append({
            "n": r["n"], "m": r["m"], "d": r["d"], "a": r["a"],
            "met": met, "ceil": ceil, "st": st, "why": why, "v": vals,
            "mb": r["mb"], "md": r["md"], "ng": ng,
            "memok": bool(member_levels), "memlv": member_levels[0] if member_levels else None,
            "best": None if blocked else next(n for t, n in dcp.LEVELS if ceil >= t),
            "now": next((n for t, n in dcp.LEVELS if met >= t and n in member_levels), None),
            "asof": asof, "csp": r["csp"], "status": r["status"],
            "out": blocked, "twice": r["n"] in twice,
        })
    out.sort(key=lambda c: (c["ceil"], c["met"], -len(c["m"])))

    # Reachability alone says little early in the year, when nothing has died.
    # What bites is the next window to shut and who loses a goal when it does.
    close = []
    for i in (8, 9, 10, 11):
        act, _dead, opens = win[i]
        if act < today:
            continue
        n = sum(1 for c in out if c["v"][i] is not None and c["v"][i] < dcp.TARGETS[i]
                and (i != dcp.OFFICER_LIST or c["twice"] and c["md"]))
        if n:
            close.append({"lbl": dcp.ROW_NAMES[i], "date": act.isoformat(),
                          "days": (act - today).days, "clubs": n,
                          "open": today >= opens, "opens": opens.isoformat()})
    close.sort(key=lambda x: x["days"])

    for c in out:
        nd = [(win[i][0], dcp.ROW_NAMES[i]) for g in dcp.GOALS for i in g["r"]
              if not (c["v"][i] is not None and c["v"][i] >= dcp.TARGETS[i])
              and win[i][0] >= today and (i != dcp.OFFICER_LIST or c["twice"])]
        c["nd"], c["ndl"] = (min(nd)[0].isoformat(), min(nd)[1]) if nd else ("", "")

    # A club with no members is not running: it counts toward no average or tally.
    on = [c for c in out if c["md"]]
    agg = {"clubs": len(on),
           "dist_now": sum(1 for c in on if c["met"] >= dcp.DISTINGUISHED),
           "dist_live": sum(1 for c in on if c["met"] < dcp.DISTINGUISHED and not c["out"]),
           "dist_out": sum(1 for c in on if c["out"]),
           "at_risk": sum(1 for c in on if c["out"]),
           "train_dead": sum(1 for c in on if c["st"][8] == "d"),
           "train_open": sum(1 for c in on if c["st"][8] == "o"),
           "memok": sum(1 for c in on if c["memok"]),
           "avg_met": round(sum(c["met"] for c in on) / max(len(on), 1), 2),
           "close": close}

    return {"py": py, "asof": asof, "asof_iso": asof_iso, "today": today.isoformat(),
            "end": end.isoformat(), "days": (end - today).days,
            "acts": [win[i][0].isoformat() for i in range(12)],
            "targets": dcp.TARGETS, "rows": dcp.ROW_NAMES,
            "goals": dcp.GOAL_NAMES, "clubs": out, "agg": agg,
            "generated": C.stamp(), "timezone": C.TIMEZONE,
            "source": f"dashboards.toastmasters.org - {C.district_name(district)}",
            "district": C.district_name(district)}


def add_visits(clubs, visits):
    """Put each club's visit rounds on its record, where the export names it."""
    for c in clubs:
        if visits and c["n"] in visits:
            c["vis"] = visits[c["n"]]


def district_months(district, py, today, old):
    """Month-end district goals, newest first. Dates already in old are kept."""
    have = {g["asof_iso"]: g for g in old}
    out = []
    for day in reversed(C.month_ends(py, today)):
        g = have.get(day.isoformat()) or dashboards.district_goals_on(district, day)
        if g:
            out.append(g)
    return out


def _read(path):
    """A JSON file, or {} if there is none yet."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def keep_years(old):
    """Last week's data.json, ready to publish again.

    A district created this year gets its clubs from crosslink.py, which fills
    them afresh, so last week's are cleared.
    """
    hist = dict(old, site=_site_for_publishing())
    if not hist["years"]:
        hist.update(clubs=[], imp=[], dec=[])
        hist.pop("cyears", None)
    return hist


def finished_years(district, old, keep_history):
    """The data.json document, from `old` where that is allowed and still good.

    Finished years do not change, so a file fetched since the archive settled
    has them all. A year already on file cannot vanish: an outage answers with
    an empty report, which would otherwise read as a district too young for it.
    """
    if (keep_history and old
            and datetime.date.fromisoformat(old["generated"]) >= C.archive_settled()):
        return keep_years(old)
    hist = build_history(district)
    lost = set(old.get("years", [])) & set(C.program_years()) - set(hist["years"])
    if lost:
        raise dashboards.FetchError(f"{district}: no clubs in {sorted(lost)}, which are on file")
    return hist


def write(district, keep_history=False):
    """Both files for one district. Returns (history clubs, live clubs, years).

    With keep_history, finished years already on file are not fetched again.

    A district dissolved in a realignment has finished years and no open one.
    Its live.json is removed rather than written empty, so the page can tell
    "no longer a district" from "the in-year fetch failed" — which look the
    same to a reader and mean opposite things.

    A page beside the club list that fails to answer keeps the figures this
    year's last build had for it.
    """
    out_dir = C.p("docs", "d", district)
    os.makedirs(out_dir, exist_ok=True)
    hist_path = os.path.join(out_dir, "data.json")
    hist = finished_years(district, _read(hist_path), keep_history)
    live = build_live(district)
    with open(hist_path, "w", encoding="utf-8") as fh:
        json.dump(hist, fh, separators=(",", ":"))

    live_path = os.path.join(out_dir, "live.json")
    old = _read(live_path)
    if live["clubs"]:
        names = {c["n"]: c["m"] for c in hist["clubs"]}
        names.update({c["n"]: c["m"] for c in live["clubs"]})
        live["oct1"] = oct1.build(district, live["py"], names, live["clubs"])
        live["divgoals"] = dashboards.division_goals(district)
        live["distgoals"] = dashboards.district_goals(district)
        live["distreqs"] = dashboards.district_requirements().get(district)
        same_year = old if old.get("py") == live["py"] else {}
        for key in ("oct1", "divgoals", "distgoals", "distreqs"):
            live[key] = live[key] or same_year.get(key)
        live["distmonths"] = district_months(district, live["py"], C.today_local(),
                                             same_year.get("distmonths", []))
        add_visits(live["clubs"], dashboards.club_visits(district, live["py"])
                   or {c["n"]: c["vis"] for c in same_year.get("clubs", []) if "vis" in c})
        with open(live_path, "w", encoding="utf-8") as fh:
            json.dump(live, fh, separators=(",", ":"))
    else:
        for stale in (live_path, os.path.join(out_dir, "inyear.xlsx")):
            if os.path.exists(stale):
                os.remove(stale)
    return len(hist["clubs"]), len(live["clubs"]), len(hist["years"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: uv run scripts/build_district.py <district id>")
    h, l, y = write(sys.argv[1])
    print(f"district {sys.argv[1]}: {h} clubs over {y} finished years, {l} live")
