"""Adoption measured with its counter-metrics: eight weeks of the Kestrel desk (designed weekly figures).

Adoption that is counted only as use cannot tell a trusted tool from a rubber stamp. Each week's use metrics
are read beside override rate, dwell and catch-trial detection.
"""
from __future__ import annotations

WEEKS = [   # eligible, decided in the tool, decided outside it (shadow), overrides, median dwell s, catch trials (hit, n), TLX
    dict(week=1, eligible=5320, in_tool=2234, shadow=610, override=0.141, dwell=88, catch=(131, 150), tlx=58),
    dict(week=2, eligible=5320, in_tool=3139, shadow=402, override=0.122, dwell=84, catch=(133, 152), tlx=55),
    dict(week=3, eligible=5320, in_tool=3990, shadow=233, override=0.104, dwell=79, catch=(130, 149), tlx=51),
    dict(week=4, eligible=5320, in_tool=4522, shadow=118, override=0.095, dwell=74, catch=(132, 151), tlx=49),
    dict(week=5, eligible=5320, in_tool=4841, shadow=61, override=0.088, dwell=66, catch=(127, 148), tlx=47),
    dict(week=6, eligible=5320, in_tool=4948, shadow=40, override=0.061, dwell=44, catch=(114, 150), tlx=44),
    dict(week=7, eligible=5320, in_tool=4974, shadow=31, override=0.047, dwell=35, catch=(106, 151), tlx=42),
    dict(week=8, eligible=5320, in_tool=4995, shadow=27, override=0.041, dwell=31, catch=(99, 149), tlx=41),
]
CATCH_FLOOR = 0.80
SHADOW_MAX = 0.05


def lint(weeks=WEEKS):
    base = weeks[0]
    out = []
    for w in weeks:
        use = w["in_tool"] / w["eligible"]
        shadow = w["shadow"] / w["eligible"]
        hit, n = w["catch"]
        det = hit / n
        why = []
        if shadow > SHADOW_MAX:
            why.append(f"shadow work {shadow:.1%} of eligible")
        if w["override"] < 0.5 * base["override"] and det < CATCH_FLOOR:
            why.append(f"overrides down to {w['override']:.1%} while catch-trial detection is {det:.0%}")
        elif det < CATCH_FLOOR:
            why.append(f"catch-trial detection {det:.0%} below {CATCH_FLOOR:.0%}")
        if w["dwell"] < 0.5 * base["dwell"]:
            why.append(f"median dwell {w['dwell']} s, under half of week 1")
        out.append(dict(week=w["week"], use=use, shadow=shadow, override=w["override"], dwell=w["dwell"],
                        detection=det, catch=w["catch"], tlx=w["tlx"], flags=why))
    return out
