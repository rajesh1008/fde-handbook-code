"""Kestrel Review Desk: the labeled synthetic world of the Chapter 18 lab (case KR-1810, seed 18).

A card-dispute review desk invented for this edition. An AI system drafts a decision on each disputed card
transaction (refund, deny, or ask the cardholder for evidence) and human reviewers approve or override it.
Every count, rate, time, reviewer and screen here is a stand-in chosen to make the methods visible.
"""
SEED = 18
CASE = "KR-1810"
DESK = "Kestrel Review Desk"
NOTE = ("Labeled synthetic lab (Kestrel Review Desk, case KR-1810, seed 18): a card-dispute review desk invented "
        "for this edition. Every count, rate, time, reviewer and screen is a stand-in; it is not a Caldwell, "
        "Greystone, Pennant, Northline, Meridian, Solstice, Larkspur or Tamarack event, not a published study, "
        "and not a measurement of any real reviewer.")
LABELS = ("refund", "deny", "evidence")
LABEL_SHARE = (0.50, 0.30, 0.20)
# business day 08:00-18:00, disputes arriving per hour (stand-in)
HOURS = list(range(8, 18))
HOURLY = [52, 88, 120, 136, 128, 96, 110, 132, 118, 84]
# handle time: standard cases and complex cases (minutes, stand-in), and their mix
HANDLE = {"standard": 2.8, "complex": 6.0}
MIX = {"standard": 0.75, "complex": 0.25}
MEAN_HANDLE_MIN = sum(HANDLE[k] * MIX[k] for k in HANDLE)        # 3.6 minutes with AI-first review
# service objective agreed with the desk owner (stand-in): at most 10% of disputes wait more than 5 minutes
# for a reviewer, and no hour planned above 85% reviewer utilization
WAIT_T_MIN = 5.0
WAIT_TARGET = 0.10
MAX_UTIL = 0.85
SHRINKAGE = 0.25    # breaks, catch-trial calibration, training and proficiency checks, as a share of paid time
REVIEWERS = [f"R{i}" for i in range(1, 9)]
# mean handle time by review design (minutes, stand-in): the AI draft shown first, the reviewer's own
# decision recorded before the draft is shown, and no AI at all (an outage, or a proficiency check)
HANDLE_BY_ARM = {"ai-first": 3.6, "decide-first": 4.2, "unassisted": 5.0}
