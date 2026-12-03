"""Promotion controls: approvals and separation of duties, change freeze, provider snapshot retirement,
drift you did not ship, and a signed release record over the evidence chain."""
from __future__ import annotations
import hashlib
import hmac
import json
from datetime import date
from .. import acceptance as acc
from ..subeval.rates import wilson
from .world import OWNERS, FREEZE, SNAPSHOT_RETIRES

LAB_KEY = b"larkspur-lab-demo-key"   # a demonstration key in the lab, not a secret


def lint_approvals(author: str, approvals: list[tuple[str, str]], changed: list[str], day: str,
                   emergency: bool = False, retro_review_due: str = "") -> list[str]:
    out = []
    people = {p for p, _ in approvals}
    roles = {r for _, r in approvals}
    if author in people:
        out.append(f"author {author} cannot approve their own release")
    if len(people - {author}) < 2:
        out.append(f"needs two approvers other than the author; has {len(people - {author})}")
    for k in changed:
        need = OWNERS.get(k)
        if need and need not in {r for p, r in approvals if p != author}:
            out.append(f"changed '{k}' needs approval by the {need}")
    d = date.fromisoformat(day)
    a, b = (date.fromisoformat(x) for x in FREEZE)
    if a <= d <= b:
        if not emergency:
            out.append(f"{day} is inside the change freeze {FREEZE[0]} to {FREEZE[1]}")
        elif not retro_review_due or (date.fromisoformat(retro_review_due) - d).days > 2:
            out.append("emergency release inside the freeze needs a retrospective review within 2 days")
    return out


def retirement(model: str, day: str, warn_days: int = 45) -> dict:
    r = SNAPSHOT_RETIRES.get(model)
    if not r:
        return dict(model=model, retires=None, days_left=None, requalify=True,
                    note="no retirement date on record; treat as unknown and requalify")
    left = (date.fromisoformat(r) - date.fromisoformat(day)).days
    return dict(model=model, retires=r, days_left=left, requalify=left <= warn_days,
                note=("requalification due before retirement" if left <= warn_days else "within support"))


def weekly_drift(errors: list[int], n: int, min_delta: float = 0.05) -> list[dict]:
    """Re-score of production on a frozen set each week, against week 1. The same alarm as Section 15.19."""
    base = errors[0]; out = []
    for w, e in enumerate(errors, start=1):
        delta = (e - base) / n
        lo = wilson(e, n)[0]; up_b = acc.error_upper_bound(base, n)
        fired = w > 1 and n >= 30 and (delta >= min_delta or up_b < lo)
        out.append(dict(week=w, errors=e, rate=round(e / n, 6), delta=round(delta, 6), alarm=fired))
    return out


def _canon(rec: dict) -> bytes:
    return json.dumps(rec, sort_keys=True, separators=(",", ":")).encode()


def sign(rec: dict, key: bytes = LAB_KEY) -> str:
    return hmac.new(key, _canon(rec), hashlib.sha256).hexdigest()


def verify_signature(rec: dict, sig: str, key: bytes = LAB_KEY) -> bool:
    return hmac.compare_digest(sign(rec, key), sig)
