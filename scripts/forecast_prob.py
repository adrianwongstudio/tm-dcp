"""From three projected figures to the chance of each level: past forecast errors
at the same month end, then a logistic recalibration. Shared by the backtest and
the weekly apply."""
import numpy as np

KEYS = ("paid", "payments", "dist")
PRED = {"paid": "paid_pred", "payments": "pay_pred", "dist": "dist_pred"}


def ratios(row):
    """Actual over projected for [paid, payments, dist] of one backtest row."""
    return [row["act"][k] / row[PRED[k]] if row[PRED[k]] > 0 else 1.0 for k in KEYS]


def raw_probs(cur, preds, pool):
    """P(level >= L) for L=1..4: the share of past error rows that, applied to the
    projections together, clear all three goals of that level."""
    out = []
    for L in range(4):
        goals = [cur[k]["goals"][L] for k in KEYS]
        out.append(sum(all(preds[i] * h[i] >= goals[i] for i in range(3)) for h in pool) / len(pool))
    return out


def goal_chances(cur, preds, pool):
    """Per goal at Distinguished: the share of past error rows that meet that goal alone."""
    return [sum(preds[i] * h[i] >= cur[k]["goals"][0] for h in pool) / len(pool)
            for i, k in enumerate(KEYS)]


def logit(p):
    p = np.clip(p, 0.005, 0.995)
    return np.log(p / (1 - p))


def fit_platt(raw, y):
    """(a, b) of y ~ a + b*logit(raw): Newton steps, ridge 1e-3 toward a=0, b=1."""
    X = np.column_stack([np.ones(len(raw)), logit(np.array(raw))])
    y = np.array(y, float)
    w = np.array([0.0, 1.0])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w))
        H = X.T @ (X * (p * (1 - p))[:, None]) + 1e-3 * np.eye(2)
        w -= np.linalg.solve(H, X.T @ (p - y) + 1e-3 * (w - [0, 1]))
    return float(w[0]), float(w[1])


def apply_platt(a, b, ge):
    """Recalibrated P(level >= L), kept non-increasing in L."""
    out = [float(1 / (1 + np.exp(-(a + b * logit(np.array([p]))[0])))) for p in ge]
    for L in range(1, 4):
        out[L] = min(out[L], out[L - 1])
    return out


def stack(rows):
    """Every (raw P, reached that level) pair of the rows, for fitting."""
    raw, y = [], []
    for r in rows:
        for L in range(4):
            raw.append(r["p_raw"][L])
            y.append(r["actual_lvl"] >= L + 1)
    return raw, y
