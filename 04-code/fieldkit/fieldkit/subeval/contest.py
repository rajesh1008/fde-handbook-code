"""Contestability: a consequential decline needs a path, evidence, an owner and a deadline."""
from __future__ import annotations
from dataclasses import dataclass
from .world import CONTEST


REQUIRED = ("decision_id", "action", "evidence_pointers", "deadline", "channel", "owner", "contest_path")


@dataclass(frozen=True)
class ContestRecord:
    decision_id: str
    action: str
    group: str
    evidence_pointers: tuple[str, ...]
    deadline: str
    channel: str
    owner: str
    contest_path: bool


def lint_record(rec: ContestRecord) -> list[str]:
    out = []
    if rec.action in ("decline", "deny", "reject") and not rec.contest_path:
        out.append(f"{rec.decision_id}: consequential {rec.action} has no contest path")
    if rec.action in ("decline", "deny", "reject") and not rec.evidence_pointers:
        out.append(f"{rec.decision_id}: consequential {rec.action} has no evidence pointer")
    if not rec.owner:
        out.append(f"{rec.decision_id}: no owner")
    if not rec.deadline:
        out.append(f"{rec.decision_id}: no deadline")
    if not rec.channel:
        out.append(f"{rec.decision_id}: no channel")
    return out


def lint_employment() -> list[str]:
    """Designed employment declines: eight sales records have no contest path."""
    out = []
    for group, d in CONTEST.items():
        if d["missing_path"]:
            out.append(f"employment.job_family.{group}: {d['missing_path']} of {d['declines']} declines have no contest path")
    return out


@dataclass(frozen=True)
class ContestStats:
    group: str
    declines: int
    missing_path: int
    filed: int
    overturned: int
    overturn_rate: float
    median_days: int
    lint: list[str]


def employment_stats() -> list[ContestStats]:
    out = []
    for group, d in CONTEST.items():
        lint = []
        if d["missing_path"]:
            lint.append(f"{d['missing_path']} of {d['declines']} declines have no contest path")
        out.append(ContestStats(
            group, d["declines"], d["missing_path"], d["filed"], d["overturned"],
            d["overturned"] / d["filed"] if d["filed"] else 0.0,
            d["median_days"], lint,
        ))
    return out
