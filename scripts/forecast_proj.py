"""The three June 30 projections for one district at one month end: membership
payments, paid clubs and Distinguished clubs. Shared by the backtest
(forecast_model.py) and the weekly apply (forecast.py)."""
import os, sys, statistics as st
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forecast_data import prev, mkey

K_SHRINK = 50   # club chances shrink toward the all-region rate with this many clubs
W_OWN = 0.5     # payments: weight on the district's own history against its region
CELLS = ["F1 + history", "F1 only", "F2 + F3", "F2 only", "F3 only", "None of the factors"]


def months_elapsed(month):
    return month - 6 if month >= 7 else month + 6


def charters(D, d, py, upto_month=None):
    """Clubs first appearing in py's month-end lists, after its first month."""
    months = D.clubs(d, py)
    keys = sorted(months)
    if not keys:
        return None
    if upto_month is not None:
        keys = [k for k in keys if k <= mkey(py, upto_month)]
    seen = {r[0] for r in months[sorted(months)[0]]}
    for rows in D.clubs(d, prev(py)).values():
        seen |= {r[0] for r in rows}
    n = 0
    for k in keys[1:]:
        for r in months[k]:
            if r[0] not in seen:
                n += 1
                seen.add(r[0])
    return n


def recognised_june(D, d, py):
    """Clubs with a Distinguished status in py's June list, or None if it is missing."""
    rows = D.clubs(d, py).get(mkey(py, 6))
    return None if rows is None else {r[0] for r in rows if r[5]}


def club_features(D, d, py, month):
    """(club, F1, F2, F3, recognised by June or None, has history) per club at the month end."""
    rows = D.clubs(d, py).get(mkey(py, month))
    if rows is None:
        return None
    hist = [recognised_june(D, d, prev(py, k)) for k in (1, 2)]
    known = [h for h in hist if h is not None]
    past = set().union(*known)
    final = recognised_june(D, d, py)
    out = []
    for r in rows:
        n, met, mb, md, status = r[0], r[8] or 0, r[2] or 0, r[3] or 0, r[5]
        f1 = bool(status) or (met >= 5 and (md >= 20 or md - mb >= 3))
        f2 = (not f1) and met >= 3 and md >= 13
        out.append((n, f1, f2, n in past, None if final is None else n in final, bool(known)))
    return out


def cell(f1, f2, f3):
    if f1:
        return "F1 + history" if f3 else "F1 only"
    return {(1, 1): "F2 + F3", (1, 0): "F2 only", (0, 1): "F3 only", (0, 0): "None of the factors"}[(int(f2), int(f3))]


def club_chances(D, train, month):
    """{region: {cell: chance a club recognised at the month end finishes recognised}},
    from the training years, shrunk to the all-region rate."""
    count = defaultdict(lambda: [0, 0])
    for d in D.dy:
        for py in train:
            for n, f1, f2, f3, y, known in club_features(D, d, py, month) or []:
                if y is None or not known:
                    continue
                for key in ((D.region[d], cell(f1, f2, f3)), ("ALL", cell(f1, f2, f3))):
                    count[key][0] += y
                    count[key][1] += 1
    out = {}
    for reg in set(D.region.values()):
        out[reg] = {}
        for c in CELLS:
            ak, an = count[("ALL", c)]
            k, n = count[(reg, c)]
            out[reg][c] = (k + K_SHRINK * (ak / an if an else 0)) / (n + K_SHRINK)
    return out


def pay_share(D, d, py, month):
    r, j = D.rec(d, py, month), D.jun(d, py)
    if r and j and j["payments"]["now"] > 0:
        return r["payments"]["now"] / j["payments"]["now"]
    return None


def share_ok(s):
    return s is not None and 0 < s <= 1.2


def region_pay_share(D, region, train, month):
    """The region's median share of June payments already collected at the month end."""
    vals = [s for d in D.dy if D.region[d] == region for py in train
            if share_ok(s := pay_share(D, d, py, month))]
    return st.median(vals) if vals else None


def paid_other(D, d, py, month):
    """Net paid-club change after the month end that is not a new charter, as a share of base."""
    r, j = D.rec(d, py, month), D.jun(d, py)
    if not (r and j):
        return None
    after = (charters(D, d, py) or 0) - (charters(D, d, py, month) or 0)
    return (j["paid"]["now"] - r["paid"]["now"] - after) / r["paid"]["base"]


def project_payments(D, d, month, train, cur, reg_share):
    """Payments now over the usual share collected by this month end: half the
    district's own, half its region's."""
    own = [s for py in train if share_ok(s := pay_share(D, d, py, month))]
    own_f = st.mean(own) if own else None
    share = (W_OWN * own_f + (1 - W_OWN) * reg_share) if (own_f and reg_share) else (own_f or reg_share)
    return cur["payments"]["now"] / share


def project_paid(D, d, Y, month, train, cur):
    """Paid clubs now + charters still to come + the usual non-charter change."""
    so_far = charters(D, d, Y, month) or 0
    hist = [c / D.jun(d, py)["paid"]["base"] * cur["paid"]["base"]
            for py in train if D.jun(d, py) and (c := charters(D, d, py)) is not None]
    others = [o for py in train if (o := paid_other(D, d, py, month)) is not None]
    if len(hist) == len(train) and others:
        remaining = max(0.0, st.mean(hist) - so_far)
    else:
        remaining = so_far / months_elapsed(month) * (12 - months_elapsed(month))
        others = [o for dd in D.dy if D.region[dd] == D.region[d] for py in train
                  if (o := paid_other(D, dd, py, month)) is not None]
    other = st.mean(others) if others else 0.0
    return cur["paid"]["now"] + remaining + other * cur["paid"]["base"]


def project_dist(D, d, Y, month, chances):
    feats = club_features(D, d, Y, month) or []
    return sum(chances[D.region[d]][cell(f1, f2, f3)] for _, f1, f2, f3, *_ in feats)


def project(D, d, Y, month, chances, reg_share, train=None):
    """{"cur", "paid_pred", "pay_pred", "dist_pred"} or None with no month-end record."""
    train = train or [prev(Y, 2), prev(Y, 1)]
    cur = D.rec(d, Y, month)
    if not cur:
        return None
    return {"cur": cur,
            "pay_pred": project_payments(D, d, month, train, cur, reg_share),
            "paid_pred": project_paid(D, d, Y, month, train, cur),
            "dist_pred": project_dist(D, d, Y, month, chances)}
