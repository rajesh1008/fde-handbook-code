"""Chapter 12 lab: graph-guided retrieval vs a lexical/vector baseline on a stand-in corpus.

The library is labeled synthetic (fieldkit.graphrag, seed 12). It is not a Caldwell extract.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "fieldkit"))
from fieldkit.graphrag import format_report

if __name__ == "__main__":
    print(format_report(), end="")
