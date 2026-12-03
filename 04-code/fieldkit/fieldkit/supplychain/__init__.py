"""fieldkit.supplychain (Definitive Edition, Chapter 20): the agent's injection channels beyond the document,
the security regression suite, memory and permission gates, the AI bill of materials, artifact and dependency
checks, and the security incident playbook.

Everything the lab measures with this package is labeled synthetic (case SR-2032, seed 20): stand-in servers,
tools, packages, model files, attacks and durations chosen to make the methods visible. Nothing here is Greystone,
Caldwell, Pennant or Harbourline data, and nothing here is a new engagement event."""
from . import world, mcptrust, regression, aibom, artifacts, incident, scenario  # noqa: F401
