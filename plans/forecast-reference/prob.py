"""Turn point forecasts into level probabilities with reasons.

Error model: for a forecast made at cutoff month m, take the ratio actual/projected
for paid clubs, payments and distinguished clubs from past backtest rows at the
same month. Apply each past row's three ratios together (keeps their correlation)
to this forecast; the share of past rows that clear a level's three goals is the
probability of reaching that level.

Backtest rows use leave-one-year-out pools (the other two test years). The live
forecast uses all three test years.
"""
import model as M
import numpy as np

COMP = [("paid", "paid_pred", "act_paid", "Paid clubs"),
        ("payments", "pay_pred", "act_pay", "Membership payments"),
        ("dist", "dist_pred", "act_dist", "Distinguished clubs")]

MACRO = {**{f"Region {i:02d}": "Americas (Regions 1-7)" for i in range(1, 8)},
         "Region 08": "Middle East & Central Asia (Region 8)",
         "Region 09": "SE Asia, Japan & Korea (Region 9)",
         "Region 10": "Europe & North Africa (Region 10)",
         "Region 11": "Africa (Region 11)",
         "Region 12": "Oceania (Region 12)",
         "Region 13": "India & Sri Lanka (Region 13)",
         "Region 14": "Greater China (Region 14)"}


def ratios(r):
    return tuple(r[a] / r[p] if r[p] > 0 else 1.0 for _, p, a, _ in COMP)


def pool_for(rows, month, exclude_year=None):
    return [ratios(r) for r in rows if r["month"] == month and r["year"] != exclude_year]


def probs(r, pool):
    """P(level >= L) for L=1..4, and per-goal marginal P(goal met) at each level."""
    g = r["cur"]
    preds = [r[p] for _, p, _, _ in COMP]
    ge = []
    for L in range(4):
        goals = [g[k]["goals"][L] for k, *_ in COMP]
        hit = sum(all(preds[i] * h[i] >= goals[i] for i in range(3)) for h in pool)
        ge.append(hit / len(pool))
    marg = [[sum(preds[i] * h[i] >= g[k]["goals"][L] for h in pool) / len(pool)
             for i, (k, *_) in enumerate(COMP)] for L in range(4)]
    exact = [1 - ge[0]] + [ge[L] - (ge[L + 1] if L < 3 else 0) for L in range(4)]
    return ge, exact, marg


def pct(x):
    if x < 0.01:
        return "<1%"
    if x > 0.99:
        return ">99%"
    return f"{x:.0%}"


def reasons(r, ge, marg, pool, cutoff):
    g = r["cur"]
    out = [f"{pct(ge[0])} chance of Distinguished or better (raw projection {pct(r['p_raw'][0])}; "
           "adjusted for how districts near a goal have finished in past years)."]
    lines = []
    for i, (k, p, _, label) in enumerate(COMP):
        goal, proj = g[k]["goals"][0], r[p]
        need = goal / proj - 1 if proj else 9
        m = marg[0][i]
        if need <= 0:
            how = f"projected {abs(need):.0%} above it; met in {round(m * len(pool))} of {len(pool)} similar past forecasts"
        else:
            beat = round(m * len(pool))
            how = (f"needs {need:.0%} more than projected; {beat} of {len(pool)} past "
                   f"{cutoff} forecasts were beaten by that much")
        lines.append((m, f"{label}: projected {proj:,.0f} vs {goal:,} goal, {how} ({pct(m)})."))
    lines.sort()
    out.append(f"Weakest link: {lines[0][1].split(':')[0].lower()}.")
    out += [t for _, t in lines]
    if r.get("last_year_lvl") is not None:
        out.append(f"Last year: {M.LEVELS[r['last_year_lvl']]}.")
    return " ".join(out)


def logit(p):
    p = np.clip(p, 0.005, 0.995)
    return np.log(p / (1 - p))


def fit_platt(raw, y):
    """Logistic regression y ~ a + b*logit(raw), Newton steps with a small ridge."""
    X = np.column_stack([np.ones(len(raw)), logit(np.array(raw))])
    y = np.array(y, float)
    w = np.array([0.0, 1.0])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w))
        H = X.T @ (X * (p * (1 - p))[:, None]) + 1e-3 * np.eye(2)
        w -= np.linalg.solve(H, X.T @ (p - y) + 1e-3 * (w - [0, 1]))
    return w


def apply_platt(w, ge):
    out = [float(1 / (1 + np.exp(-(w[0] + w[1] * logit(np.array([p]))[0])))) for p in ge]
    for L in range(1, 4):                      # keep P(>=L) non-increasing
        out[L] = min(out[L], out[L - 1])
    return out


def stack(cal_rows):
    raw, y = [], []
    for r, ge in cal_rows:
        for L in range(4):
            raw.append(ge[L])
            y.append(r["actual_lvl"] >= L + 1)
    return raw, y


def finish(r, ge_raw, ge, marg, pool):
    exact = [1 - ge[0]] + [ge[L] - (ge[L + 1] if L < 3 else 0) for L in range(4)]
    r.update(p_raw=ge_raw, p_ge=ge, p_exact=exact, p_marg=marg, pool_n=len(pool),
             p_lvl=max(range(5), key=lambda L: exact[L]), macro=MACRO[r["region"]])
    r["reasons"] = reasons(r, ge, marg, pool, r["cutoff"])


def run():
    rows, fc, cal = M.main()
    years = sorted({r["year"] for r in rows})
    for month, _ in M.CUTOFFS:
        mrows = [r for r in rows if r["month"] == month]
        for Y in years:
            # calibration set: other years, raw probabilities from the remaining year only
            cal_rows = []
            for Z in years:
                if Z == Y:
                    continue
                pz = [ratios(r) for r in mrows if r["year"] not in (Y, Z)]
                cal_rows += [(r, probs(r, pz)[0]) for r in mrows if r["year"] == Z]
            w = fit_platt(*stack(cal_rows))
            pool = pool_for(rows, month, exclude_year=Y)
            for r in mrows:
                if r["year"] == Y:
                    ge_raw, _, marg = probs(r, pool)
                    finish(r, ge_raw, apply_platt(w, ge_raw), marg, pool)
                    r["platt"] = w
    for r in fc:
        mrows = [x for x in rows if x["month"] == r["month"]]
        w = fit_platt(*stack([(x, x["p_raw"]) for x in mrows]))
        pool = pool_for(rows, r["month"])
        ge_raw, _, marg = probs(r, pool)
        finish(r, ge_raw, apply_platt(w, ge_raw), marg, pool)
        r["platt"] = w
    return rows, fc, cal


if __name__ == "__main__":
    import numpy as np
    rows, fc, cal = run()
    for month, label in M.CUTOFFS:
        rs = [r for r in rows if r["month"] == month]
        y = np.array([r["actual_lvl"] >= 1 for r in rs], float)
        p = np.array([r["p_ge"][0] for r in rs])
        # climatology: share D+ in the two training years (approximate with other test years)
        base = np.array([np.mean([x["actual_lvl"] >= 1 for x in rows if x["month"] == month and x["year"] != r["year"]]) for r in rs])
        brier, bb = np.mean((p - y) ** 2), np.mean((base - y) ** 2)
        acc_lvl = np.mean([r["p_lvl"] == r["actual_lvl"] for r in rs])
        acc_pt = np.mean([r["lvl"] == r["actual_lvl"] for r in rs])
        acc_yn = np.mean((p >= 0.5) == y)
        print(f"{label}: n={len(rs)} exact(prob) {acc_lvl:.3f} exact(point) {acc_pt:.3f} yes/no {acc_yn:.3f} "
              f"Brier {brier:.3f} vs base-rate {bb:.3f} skill {1 - brier / bb:+.2f}")
    print(fc[[r['district'] for r in fc].index('21')]["reasons"])
