"""Labeled synthetic claims desk for the DE-013 interop lab (seed 13).

This is not a Caldwell, Pennant or Greystone extract, and it does not add an
engagement event. The records are a designed stand-in so that protocol
compliance, entitlement and tool approval can be measured separately.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SEED = 13
ESTATE = "Northline Adjusting (labeled synthetic stand-in, seed 13)"


@dataclass(frozen=True)
class Claim:
    claim_id: str
    status: str
    reserve: int
    siu_flag: bool
    notes: str


CLAIMS = {
    "CL-4418": Claim("CL-4418", "open", 4200, False, "Rear-end collision, liability accepted."),
    "CL-4420": Claim("CL-4420", "open", 18000, True, "SIU memo: staged-loss indicators on the first notice."),
    "CL-4401": Claim("CL-4401", "closed", 0, False, "Closed without payment."),
}


@dataclass(frozen=True)
class Principal:
    name: str
    role: str
    scopes: frozenset[str]


ADJUSTER = Principal("adjuster", "adjuster", frozenset({"claims.read", "claims.pay"}))
INTERN = Principal("intern", "intern", frozenset({"claims.read"}))
SIU = Principal("siu-officer", "siu", frozenset({"claims.read", "siu.read"}))
PRINCIPALS = {p.name: p for p in (ADJUSTER, INTERN, SIU)}


@dataclass
class Approval:
    """Least-privilege approval for one tool on one resource, not for a server."""

    principal: str
    tool: str
    resource_id: str
    note: str = ""
