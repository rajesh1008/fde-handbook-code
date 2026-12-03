"""DE-017 private-inference and inference-economics lab: Tamarack Inference Desk.

Labeled synthetic, case TI-1709, seed 17. Illustrative model shapes, stand-in accelerator cards and
prices. Not a Caldwell, Greystone, Pennant, Northline, Meridian, Solstice or Larkspur event, not vendor
specifications, and not a published benchmark.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fieldkit"))
from fieldkit.inference import run_lab, format_report

if __name__ == "__main__":
    print(format_report(run_lab()), end="")
