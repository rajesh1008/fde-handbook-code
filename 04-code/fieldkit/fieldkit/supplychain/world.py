"""Seed, case label and the deterministic hash-uniform used by the Chapter 20 stand-ins."""
import hashlib

SEED = 20
CASE = "SR-2032"
NOTE = ("Labeled synthetic (security review lab, case SR-2032, seed 20): stand-in MCP servers, tool descriptions, "
        "peer-agent messages, memory writes, attacks, benign tasks, packages, model files, licenses and incident "
        "durations chosen to make the methods visible. Not customer data, not a new engagement event, not a "
        "published study, not a real package index and not a vendor's model.")


def u(*key) -> float:
    h = hashlib.sha256("|".join(map(str, (SEED,) + key)).encode()).hexdigest()
    return int(h[:12], 16) / 16 ** 12
