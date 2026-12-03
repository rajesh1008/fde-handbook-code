"""DE-013 interoperability lab: independently written agents, MCP, A2A, gateway.

Labeled synthetic stand-in (seed 13). Not a Caldwell, Pennant or Greystone event.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fieldkit"))
from fieldkit.interop import run_lab, format_report

if __name__ == "__main__":
    print(format_report(run_lab()))
