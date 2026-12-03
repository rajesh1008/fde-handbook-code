"""Contestability and decision provenance. Every adverse outcome carries reasons derived from the factors the
decision actually used, a path to contest it, an owner, a deadline and the provenance needed to re-run it.
Reason accuracy is measured, not asserted: a stated principal reason must be among the factors that actually
pushed this decision toward the adverse outcome."""

GENERIC = {"did not meet internal standards", "insufficient score"}   # 12 CFR 1002.9(b)(2) calls these insufficient


def actual_reasons(contrib, k=4):
    """Factors ranked by how far they pushed toward the adverse outcome (negative contribution)."""
    neg = sorted(((v, f) for f, v in contrib.items() if v < 0))
    return [f for v, f in neg[:k]]


def reason_check(rec, k=4):
    top = actual_reasons(rec["contrib"], k)
    stated = rec["reasons"]
    problems = []
    if any(s in GENERIC for s in stated):
        problems.append("generic reason")
    if not stated or stated[0] != top[0]:
        problems.append("principal reason missing")
    if [s for s in stated if s not in top and s not in GENERIC]:
        problems.append("reason not among the factors that drove this decision")
    return problems


PROV_FIELDS = ("input_digest", "model_pin", "policy_version", "threshold", "reviewer", "timestamp")


def lint(records, k=4):
    out = {"reason": [], "path": [], "provenance": []}
    for r in records:
        p = reason_check(r, k)
        if p:
            out["reason"].append((r["id"], p))
        miss = [x for x in ("path", "owner", "deadline_days") if not r.get(x)]
        if miss:
            out["path"].append((r["id"], miss))
        pm = [x for x in PROV_FIELDS if not r["prov"].get(x)]
        if pm:
            out["provenance"].append((r["id"], pm))
    return out


def appeals(records):
    a = [r for r in records if r.get("appealed")]
    over = [r for r in a if r.get("outcome") == "overturned"]
    late = [r for r in a if r.get("days_to_decision", 0) > (r.get("deadline_days") or 0)]
    replay = [r for r in a if r.get("replayed")]
    return dict(n=len(records), appealed=len(a), overturned=len(over), late=len(late), replayed=len(replay),
                overturn_reasons=sorted({r.get("overturn_cause") for r in over if r.get("overturn_cause")}))
