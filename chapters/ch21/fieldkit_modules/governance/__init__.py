"""fieldkit.governance (Definitive Edition, Chapter 21, DE-022).

Fairness as a governance decision, contestability and decision provenance, purpose and DPIA registers,
retention and deletion schedules, model/system/dataset cards and the assurance crosswalk with a
public-sector overlay. Every number the chapter prints comes from the labeled synthetic world in
world.py (case GV-2122, seed 22). Nothing here decides whether a law applies: the registers carry an
applicability field that only counsel may fill.
"""
from . import sources, fairness, contest, purposes, retention, cards, crosswalk, world  # noqa: F401
