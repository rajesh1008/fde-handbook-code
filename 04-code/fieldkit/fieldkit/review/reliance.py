"""Automation bias and overreliance: three review designs on the same 480 disputes (designed counts).

The counts are designed for the lab so that the arithmetic is visible; they are chosen to point in the
direction the published studies report, and they do not reproduce any paper's numbers.
Arms: unassisted (no AI), ai-first (the AI draft is shown with the case), decide-first (the reviewer records
a decision before the draft is shown and may then update it, a cognitive forcing design).
"""
from __future__ import annotations
import math
from .vigilance import wilson

N_CASES = 480
AI_WRONG = 72          # the AI draft is wrong on 72 of the 480 disputes (85.0% accurate)
# per arm: on AI-right cases (n=408) how many the reviewer kept (agree) or changed (override, always wrong);
# on AI-wrong cases (n=72) how many the reviewer accepted (agree, wrong), overrode correctly, or overrode
# to another wrong decision. For unassisted, "agree" means the reviewer independently reached the AI's draft.
DESIGN = {
    "unassisted":   dict(right_agree=359, right_override=49, wrong_agree=20, wrong_fix=47, wrong_other=5),
    "ai-first":     dict(right_agree=398, right_override=10, wrong_agree=41, wrong_fix=27, wrong_other=4),
    "decide-first": dict(right_agree=391, right_override=17, wrong_agree=22, wrong_fix=45, wrong_other=5),
}
# stand-in exit-survey preference (share of reviewers who would choose to keep the design) and TLX
PREFER = {"unassisted": 0.25, "ai-first": 0.88, "decide-first": 0.50}


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Exact two-sided p for the 2x2 table [[a, b], [c, d]] (sum of tables as or less probable)."""
    r1, r2, c1, n = a + b, c + d, a + c, a + b + c + d
    def pmf(x):
        return math.comb(c1, x) * math.comb(n - c1, r1 - x) / math.comb(n, r1)
    p0 = pmf(a)
    lo, hi = max(0, r1 - (n - c1)), min(r1, c1)
    return min(1.0, sum(pmf(x) for x in range(lo, hi + 1) if pmf(x) <= p0 * (1 + 1e-9)))


def metrics(d: dict) -> dict:
    right = d["right_agree"] + d["right_override"]
    wrong = d["wrong_agree"] + d["wrong_fix"] + d["wrong_other"]
    assert right == N_CASES - AI_WRONG and wrong == AI_WRONG
    correct = d["right_agree"] + d["wrong_fix"]
    return dict(
        accuracy=correct / N_CASES, accuracy_ci=wilson(correct, N_CASES), correct=correct,
        overreliance=d["wrong_agree"] / wrong, overreliance_ci=wilson(d["wrong_agree"], wrong),
        underreliance=d["right_override"] / right, underreliance_ci=wilson(d["right_override"], right),
        caught=d["wrong_fix"] / wrong, override_rate=(d["right_override"] + d["wrong_fix"] + d["wrong_other"]) / N_CASES,
    )


def compare():
    m = {k: metrics(v) for k, v in DESIGN.items()}
    a, b = DESIGN["ai-first"], DESIGN["decide-first"]
    p_over = fisher_two_sided(a["wrong_agree"], AI_WRONG - a["wrong_agree"], b["wrong_agree"], AI_WRONG - b["wrong_agree"])
    ca, cb = m["ai-first"]["correct"], m["decide-first"]["correct"]
    p_acc = fisher_two_sided(ca, N_CASES - ca, cb, N_CASES - cb)
    ai_alone = (N_CASES - AI_WRONG) / N_CASES
    return dict(arms=m, ai_alone=ai_alone, p_overreliance_ai_vs_decide=p_over, p_accuracy_ai_vs_decide=p_acc,
                prefer=PREFER)


def errors_per_month(arm: str, monthly: int) -> dict:
    """Wrong decisions a month at the desk's volume, split into the two kinds."""
    d = DESIGN[arm]
    wrong_kept = d["wrong_agree"] + d["wrong_other"]
    return dict(accepted_wrong=monthly * wrong_kept / N_CASES, overrode_right=monthly * d["right_override"] / N_CASES,
                total=monthly * (N_CASES - metrics(d)["correct"]) / N_CASES)


def n_two_proportions(p1: float, p2: float, z_alpha: float = 1.959963984540054, z_beta: float = 0.8416212335729143) -> int:
    """Cases per arm to detect p1 against p2 (two-sided 5%, 80% power, normal approximation)."""
    pbar = (p1 + p2) / 2
    num = (z_alpha * math.sqrt(2 * pbar * (1 - pbar)) + z_beta * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p1 - p2) ** 2)
