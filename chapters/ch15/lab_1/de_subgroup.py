"""DE-015 subgroup and evaluation-driven-development lab: Solstice Decision Desk.

Labeled synthetic, case SD-1507, seed 15. Not a Caldwell, Pennant, Greystone,
Northline or Meridian event, and not a published benchmark.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fieldkit"))
from fieldkit.subeval import run_lab, format_report

if __name__ == "__main__":
    print(format_report(run_lab()), end="")
