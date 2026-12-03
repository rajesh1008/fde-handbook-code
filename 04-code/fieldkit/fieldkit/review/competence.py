"""Training and skill retention: unassisted proficiency checks (designed counts) and a takeover drill.

Each quarter every reviewer decides 40 gold disputes with no AI draft. Four reviewers rotate one day a week
onto unassisted work; four review AI drafts only. The counts are designed for the lab.
"""
from __future__ import annotations
from .vigilance import wilson
from .reliance import fisher_two_sided

GOLD_N = 40
ROTATION = ("R1", "R3", "R5", "R7")
NO_ROTATION = ("R2", "R4", "R6", "R8")
CORRECT = {   # correct of 40 at the baseline check (Q0) and after six months (Q2)
    "Q0": dict(R1=36, R2=37, R3=35, R4=36, R5=37, R6=36, R7=38, R8=35),
    "Q2": dict(R1=36, R2=33, R3=35, R4=31, R5=36, R6=29, R7=37, R8=32),
}
PASS_POINT = 0.85
PASS_LOWER = 0.70


def assess(quarter: str, n: int = GOLD_N):
    out = {}
    for r, k in CORRECT[quarter].items():
        lo, hi = wilson(k, n)
        p = k / n
        status = "pass" if p >= PASS_POINT and lo >= PASS_LOWER else ("fail" if hi < PASS_POINT else "retest")
        out[r] = dict(k=k, n=n, p=p, lo=lo, hi=hi, status=status, group="rotation" if r in ROTATION else "AI drafts only")
    return out


def group_compare(quarter: str = "Q2"):
    c = CORRECT[quarter]
    a = sum(c[r] for r in ROTATION); b = sum(c[r] for r in NO_ROTATION)
    n = GOLD_N * 4
    base = CORRECT["Q0"]
    a0 = sum(base[r] for r in ROTATION); b0 = sum(base[r] for r in NO_ROTATION)
    return dict(rotation=(a, n), no_rotation=(b, n), rotation_q0=(a0, n), no_rotation_q0=(b0, n),
                p=fisher_two_sided(a, n - a, b, n - b), p_q0=fisher_two_sided(a0, n - a0, b0, n - b0),
                p_change_no_rotation=fisher_two_sided(b0, n - b0, b, n - b))
