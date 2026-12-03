"""DE-018 human-centered review lab: Kestrel Review Desk.

Labeled synthetic, case KR-1810, seed 18. A card-dispute review desk invented for this edition; every count,
rate, time, reviewer and screen is a stand-in. Chapter 18 has no C053 original, so this lab has no engagement
clock: it is not a Caldwell, Greystone, Pennant, Northline, Meridian, Solstice, Larkspur or Tamarack event, not
a published study, and not a measurement of any real reviewer.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fieldkit"))
from fieldkit.review import run_lab, format_report

if __name__ == "__main__":
    print(format_report(run_lab()), end="")
