"""Chapter 12 lab: a memory store with expiry, provenance, entitlement and budgeted recall.

The 10-day log is labeled synthetic (fieldkit.longmem, seed 12). It is not an engagement diary.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fieldkit"))
from fieldkit.longmem import format_report

if __name__ == "__main__":
    print(format_report(), end="")
