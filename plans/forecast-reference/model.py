"""Backtest a District Distinguished Status forecast on tm-dcp data.

For each district and target year Y, forecast the June 30 level from data as of
a cutoff month (Dec 31 or Apr 30), using only Y-2 and Y-1 as history.
"""
import json, gzip, os, statistics as st, sys
from collections import defaultdict

REPO = os.environ.get("TM_DCP_REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LEVELS = ["None", "Distinguished", "Select", "President's", "Smedley"]
YEARS = ["2021-2022", "2022-2023", "2023-2024", "2024-2025", "2025-2026"]
CUR_PY = "2026-2027"
K_SHRINK = 50          # club-model shrinkage toward the all-region rate
W_OWN = 0.5            # payments: weight on district's own history vs region

# ---------------------------------------------------------------- loading
idx = json.load(open(f"{REPO}/docs/districts.json"))
REGION = {d: r["r"] for r in idx["regions"] for d in r["d"]}

DY = {}       # DY[d][py]["YYYY-MM"] = {paid, payments, dist}
for d in REGION:
    p = f"{REPO}/docs/d/{d}/distyears.json"
    if not os.path.exists(p):
        continue
    raw = json.load(open(p))
    DY[d] = {py: {m["asof_iso"][:7]: m for m in v["months"]} for py, v in raw.items()}
    live = f"{REPO}/docs/d/{d}/live.json"
    if os.path.exists(live):
        lv = json.load(open(live))
        if lv.get("py") == CUR_PY and lv.get("distmonths"):
            DY[d][CUR_PY] = {m["asof_iso"][:7]: m for m in lv["distmonths"]}

CM = defaultdict(dict)   # CM[d][py]["YYYY-MM"] = club rows
for py in YEARS + [CUR_PY]:
    for d in DY:
        p = f"{REPO}/data/monthly/{py}/{d}.json.gz"
        if os.path.exists(p):
            CM[d][py] = json.load(gzip.open(p, "rt"))


def prev(py, k=1):
    a = int(py[:4]) - k
    return f"{a}-{a + 1}"


def mkey(py, month):
    y = int(py[:4]) if month >= 7 else int(py[:4]) + 1
    return f"{y}-{month:02d}"


def level(paid, pay, dist, g):
    lv = 0
    for i in range(4):
        if paid >= g["paid"]["goals"][i] and pay >= g["payments"]["goals"][i] and dist >= g["dist"]["goals"][i]:
            lv = i + 1
    return lv


def rec(d, py, month):
    return DY.get(d, {}).get(py, {}).get(mkey(py, month))


def jun(d, py):
    return rec(d, py, 6)

# ---------------------------------------------------------------- club helpers
def club_dist_june(d, py):
    """Set of clubs recognised (any level) at June 30 of py."""
    rows = CM.get(d, {}).get(py, {}).get(mkey(py, 6))
    if rows is None:
        return None
    return {r[0] for r in rows if r[5]}


def charters(d, py, upto_month=None):
    """Clubs first appearing in py after its first reported month (in-year charters)."""
    months = CM.get(d, {}).get(py, {})
    keys = sorted(months)
    if not keys:
        return None
    if upto_month is not None:
        lim = mkey(py, upto_month)
        keys = [k for k in keys if k <= lim]
    prior = set()
    for k in CM.get(d, {}).get(prev(py), {}).values():
        prior |= {r[0] for r in k}
    seen = {r[0] for r in months[sorted(months)[0]]} | prior
    n = 0
    for k in keys[1:]:
        for r in months[k]:
            if r[0] not in seen:
                n += 1
                seen.add(r[0])
    return n


def club_features(d, py, month):
    """Rows of (club, F1, F2, F3, outcome_or_None) at the cutoff month."""
    rows = CM.get(d, {}).get(py, {}).get(mkey(py, month))
    if rows is None:
        return None
    hist = [club_dist_june(d, prev(py, k)) for k in (1, 2)]
    hist_ok = any(h is not None for h in hist)
    past = set().union(*[h for h in hist if h is not None]) if hist_ok else set()
    final = club_dist_june(d, py)
    out = []
    for r in rows:
        n, met, mb, md, stt = r[0], r[8] or 0, r[2] or 0, r[3] or 0, r[5]
        f1 = bool(stt) or (met >= 5 and (md >= 20 or md - mb >= 3))
        f2 = (not f1) and met >= 3 and md >= 13
        f3 = n in past
        y = None if final is None else (n in final)
        out.append((n, f1, f2, f3, y, hist_ok))
    return out


def cell(f1, f2, f3):
    if f1:
        return "F1 + history" if f3 else "F1 only"
    return {(1, 1): "F2 + F3", (1, 0): "F2 only", (0, 1): "F3 only", (0, 0): "None of the factors"}[(int(f2), int(f3))]


CELLS = ["F1 + history", "F1 only", "F2 + F3", "F2 only", "F3 only", "None of the factors"]
LEADER_P = {"F1 + history": 1, "F1 only": 1, "F2 + F3": 1.0, "F2 only": 0.5, "F3 only": 0.5, "None of the factors": 0}


def calibrate(train_years, month):
    """P(recognised at June | cell) by region, shrunk to the global rate."""
    cnt = defaultdict(lambda: [0, 0])
    for d in DY:
        for py in train_years:
            feats = club_features(d, py, month)
            if not feats:
                continue
            for n, f1, f2, f3, y, hist_ok in feats:
                if y is None or not hist_ok:
                    continue
                c = cell(f1, f2, f3)
                for key in ((REGION[d], c), ("ALL", c)):
                    cnt[key][0] += y
                    cnt[key][1] += 1
    table = {}
    for reg in set(REGION.values()) | {"ALL"}:
        for c in CELLS:
            gk, gn = cnt[("ALL", c)]
            g = gk / gn if gn else LEADER_P[c] / 2
            k, n = cnt[(reg, c)]
            table[(reg, c)] = ((k + K_SHRINK * g) / (n + K_SHRINK), n)
    return table, cnt

# ---------------------------------------------------------------- sub-models
def pay_share(d, py, month):
    r, j = rec(d, py, month), jun(d, py)
    if r and j and j["payments"]["now"] > 0:
        return r["payments"]["now"] / j["payments"]["now"]
    return None


def regional_pay_share(region, train, month):
    vals = [s for d in DY if REGION[d] == region for py in train
            if (s := pay_share(d, py, month)) is not None and 0 < s <= 1.2]
    return st.median(vals) if vals else None


def paid_other(d, py, month):
    """Net paid-club change after the cutoff that is not new charters, as share of base."""
    r, j = rec(d, py, month), jun(d, py)
    if not (r and j):
        return None
    after = (charters(d, py) or 0) - (charters(d, py, month) or 0)
    return (j["paid"]["now"] - r["paid"]["now"] - after) / r["paid"]["base"]


def months_elapsed(month):
    return month - 6 if month >= 7 else month + 6


def forecast(d, Y, month, cal_table, train=None):
    train = train or [prev(Y, 2), prev(Y, 1)]
    cur = rec(d, Y, month)
    if not cur:
        return None
    region = REGION[d]
    out = {"cur": cur}

    # payments
    own = [s for py in train if (s := pay_share(d, py, month)) is not None and 0 < s <= 1.2]
    reg = regional_pay_share(region, train, month)
    own_f = st.mean(own) if own else None
    f = (W_OWN * own_f + (1 - W_OWN) * reg) if (own_f and reg) else (own_f or reg)
    out.update(pay_own_share=own_f, pay_reg_share=reg, pay_share=f,
               pay_pred=cur["payments"]["now"] / f)

    # paid clubs
    so_far = charters(d, Y, month) or 0
    hist = [c / jun(d, py)["paid"]["base"] * cur["paid"]["base"]
            for py in train if jun(d, py) and (c := charters(d, py)) is not None]
    others = [o for py in train if (o := paid_other(d, py, month)) is not None]
    if len(hist) == len(train) and others:
        hist_avg = st.mean(hist)
        remaining = max(0.0, hist_avg - so_far)
        method = "Established: historical charter average (scaled to current base)"
    else:
        hist_avg = None
        remaining = so_far / months_elapsed(month) * (12 - months_elapsed(month))
        method = "New/limited history: extrapolated charter pace"
        others = [o for dd in DY if REGION[dd] == region for py in train
                  if (o := paid_other(dd, py, month)) is not None]
    other_share = st.mean(others) if others else 0.0
    out.update(charters_so_far=so_far, charters_hist_avg=hist_avg, charters_remaining=remaining,
               paid_other=other_share * cur["paid"]["base"], paid_method=method,
               paid_pred=cur["paid"]["now"] + remaining + other_share * cur["paid"]["base"])

    # distinguished clubs
    feats = club_features(d, Y, month) or []
    cal = sum(cal_table[(region, cell(f1, f2, f3))][0] for _, f1, f2, f3, *_ in feats)
    ldr = sum(LEADER_P[cell(f1, f2, f3)] for _, f1, f2, f3, *_ in feats)
    out.update(n_clubs=len(feats), n_f1=sum(1 for x in feats if x[1]),
               n_f2=sum(1 for x in feats if x[2]), n_f3=sum(1 for x in feats if x[3]),
               dist_pred=cal, dist_pred_leader=ldr)

    out["lvl"] = level(out["paid_pred"], out["pay_pred"], out["dist_pred"], cur)
    out["lvl_leader"] = level(out["paid_pred"], out["pay_pred"], out["dist_pred_leader"], cur)
    return out


COMP = (("paid", "paid_pred", "act_paid", "paid clubs"),
        ("payments", "pay_pred", "act_pay", "payments"),
        ("dist", "dist_pred", "act_dist", "distinguished clubs"))


def closeness(o, tol=0.02):
    """Clear call unless a projected figure sits within tol of a goal that decides the level."""
    cur, L = o["cur"], o["lvl"]
    margins = []
    for key, p, _, label in COMP:
        if L >= 1:
            margins.append(o[p] / cur[key]["goals"][L - 1] - 1)
        if L < 4:
            margins.append(o[p] / cur[key]["goals"][L] - 1)
    m = min(abs(x) for x in margins)
    return ("Close call" if m < tol else "Clear"), m


def miss_note(r):
    if r["lvl"] == r["actual_lvl"]:
        return "Correct"
    a, p, cur = r["actual_lvl"], r["lvl"], r["cur"]
    word = "Under" if p < a else "Over"
    parts = []
    for key, pk, ak, label in COMP:
        if p < a:   # something projected below the goal of the level actually reached
            g = cur[key]["goals"][a - 1]
            if r[pk] < g:
                parts.append(f"{label} projected {r[pk]:,.0f} vs goal {g:,}, actual {r[ak]:,}")
        else:       # something actually fell short of the projected level's goal
            g = r["jun"][key]["goals"][p - 1]
            if r[ak] < g:
                parts.append(f"{label} actual {r[ak]:,} vs goal {g:,}, projected {r[pk]:,.0f}")
    if not parts:
        parts.append("goals moved between cutoff and June 30 (base changed)")
    return f"{word}-predicted by {abs(a - p)} level(s): " + "; ".join(parts)


def advice(o):
    """Which goals stand between the forecast and the next level."""
    cur, nxt = o["cur"], o["lvl"]
    if nxt == 4:
        return "Projected at the top level (Smedley)"
    gaps = []
    for key, pred, label in (("payments", o["pay_pred"], "membership payments"),
                             ("paid", o["paid_pred"], "paid clubs"),
                             ("dist", o["dist_pred"], "distinguished clubs")):
        need = cur[key]["goals"][nxt]
        if pred < need:
            gaps.append(((need - pred) / need, f"{label}: projected {pred:,.0f} vs {need:,} needed (short {need - pred:,.0f})"))
    if not gaps:
        return "On track for every goal at the next level"
    gaps.sort(reverse=True)
    lead = "Focus on " + gaps[0][1].split(":")[0]
    return f"To reach {LEVELS[nxt + 1]}: {lead}. " + "; ".join(g[1] for g in gaps)


CUTOFFS = [(9, "Sep 30"), (10, "Oct 31"), (11, "Nov 30"), (12, "Dec 31"), (1, "Jan 31"),
           (2, "Feb 28"), (3, "Mar 31"), (4, "Apr 30"), (5, "May 31")]


def main():
    rows, cal_out = [], {}
    for Y in ["2023-2024", "2024-2025", "2025-2026"]:
        train = [prev(Y, 2), prev(Y, 1)]
        for month, label in CUTOFFS:
            cal, cnt = calibrate(train, month)
            cal_out[(Y, label)] = (cal, cnt)
            for d in sorted(DY, key=lambda x: (len(x), x)):
                j = jun(d, Y)
                if not j:
                    continue
                o = forecast(d, Y, month, cal, train)
                if not o:
                    continue
                prior = jun(d, prev(Y))
                rows.append(dict(
                    month=month, district=d, region=REGION[d], year=Y, train=" & ".join(train), cutoff=label,
                    actual_lvl=level(j["paid"]["now"], j["payments"]["now"], j["dist"]["now"], j),
                    act_paid=j["paid"]["now"], act_pay=j["payments"]["now"], act_dist=j["dist"]["now"],
                    last_year_lvl=level(prior["paid"]["now"], prior["payments"]["now"], prior["dist"]["now"], prior) if prior else None,
                    jun=j, advice=advice(o), **o))
                rows[-1]["note"] = miss_note(rows[-1])
                rows[-1]["conf"], rows[-1]["margin"] = closeness(o)
    # current year forecast from latest month
    fc = []
    Y = CUR_PY
    latest = 11
    train = [prev(Y, 2), prev(Y, 1)]
    cal, cnt = calibrate(train, latest)
    cal_out[(Y, "Nov 30")] = (cal, cnt)
    for d in sorted(DY, key=lambda x: (len(x), x)):
        o = forecast(d, Y, latest, cal, train)
        if o:
            prior = jun(d, prev(Y))
            fc.append(dict(month=latest, district=d, region=REGION[d], year=Y, train=" & ".join(train), cutoff="Nov 30",
                           last_year_lvl=level(prior["paid"]["now"], prior["payments"]["now"], prior["dist"]["now"], prior) if prior else None,
                           advice=advice(o), **o))
            fc[-1]["conf"], fc[-1]["margin"] = closeness(o)
    return rows, fc, cal_out


if __name__ == "__main__":
    rows, fc, cal = main()
    import collections
    for cut in ("Dec 31", "Apr 30"):
        rs = [r for r in rows if r["cutoff"] == cut]
        acc = lambda k: sum(r[k] == r["actual_lvl"] for r in rs if r[k] is not None) / sum(1 for r in rs if r[k] is not None)
        print(cut, len(rs), "main %.3f leader %.3f lastyr %.3f" % (acc("lvl"), acc("lvl_leader"), acc("last_year_lvl")),
              "allNone %.3f" % (sum(r["actual_lvl"] == 0 for r in rs) / len(rs)))
        print("  actual dist", collections.Counter(LEVELS[r["actual_lvl"]] for r in rs))
        print("  pred dist", collections.Counter(LEVELS[r["lvl"]] for r in rs))
        for k, a in (("pay_pred", "act_pay"), ("paid_pred", "act_paid"), ("dist_pred", "act_dist"), ("dist_pred_leader", "act_dist")):
            e = [abs(r[k] - r[a]) / max(r[a], 1) for r in rs]
            print(f"  {k} MAPE {st.mean(e):.3f} median {st.median(e):.3f}")
    print(len(fc), collections.Counter(LEVELS[r["lvl"]] for r in fc))
