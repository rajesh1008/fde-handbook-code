"""DE-016 CI/CD-for-models-and-agents lab: Larkspur Release Desk.

Labeled synthetic, case LR-1608, seed 16. Not a Caldwell, Greystone, Pennant,
Northline, Meridian or Solstice event, and not a published benchmark.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fieldkit"))
from fieldkit.promote import run_lab, format_report

if __name__ == "__main__":
    print(format_report(run_lab()), end="")
