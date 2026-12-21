"""Apply the saved forecast model to one district at one month end."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forecast_proj as P
import forecast_prob as F

TIE_ORDER = ("dist", "payments", "paid")   # the reference's order when two goals are equally likely


def forecast_district(D, model, d, Y, month):
    """{"p": [P(>=D), P(>=S), P(>=P), P(>=Smedley)], "goals", "weakest"} or None
    where the district has no month-end figures for that month."""
    c = model["cutoffs"][str(month)]
    region = D.region[d]
    proj = P.project(D, d, Y, month, c["chances"], c["pay_share"][region])
    if not proj:
        return None
    preds = [proj[F.PRED[k]] for k in F.KEYS]
    pool = c["errors"]
    p = F.apply_platt(c["a"], c["b"], F.raw_probs(proj["cur"], preds, pool))
    met = F.goal_chances(proj["cur"], preds, pool)
    goals = {k: {"proj": preds[i], "goal": proj["cur"][k]["goals"][0], "p_met": met[i]}
             for i, k in enumerate(F.KEYS)}
    weakest = min(TIE_ORDER, key=lambda k: goals[k]["p_met"])
    return {"p": p, "goals": goals, "weakest": weakest}
