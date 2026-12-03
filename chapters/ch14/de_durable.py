"""DE-014 durable execution lab: Meridian Disbursement (labeled synthetic, seed 14).

Not a Caldwell, Pennant or Greystone event and not a published benchmark.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fieldkit"))
from fieldkit.durable import run_lab, format_report

if __name__ == "__main__":
    print(format_report(run_lab()))
