"""Rollback that has been drilled: a pointer to the previous bundle digest, in-flight runs finished on
the bundle they started with (the Chapter 14 pin), and a journal-schema check that refuses a rollback
the previous bundle cannot read.
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Registry:
    history: list = field(default_factory=list)   # digests, oldest first
    pointer: int = -1

    def deploy(self, digest: str):
        self.history.append(digest); self.pointer = len(self.history) - 1

    @property
    def live(self) -> str:
        return self.history[self.pointer]

    def rollback(self) -> str:
        if self.pointer <= 0:
            raise RuntimeError("no previous bundle to roll back to")
        self.pointer -= 1
        return self.live


@dataclass(frozen=True)
class InFlight:
    run_id: str
    bundle: str          # digest the run started on
    journal_schema: int  # schema of the journal entries it has written


def drill(prev_reads: tuple[int, ...], inflight: list[InFlight], cand_digest: str, prev_digest: str) -> dict:
    """Flip the pointer back, drain the candidate's workers, and have the previous bundle resume every
    in-flight run from its journal (Chapter 14). A run whose journal the previous bundle cannot read is
    not resumable; it goes to a person, and the drill fails."""
    reg = Registry(); reg.deploy(prev_digest); reg.deploy(cand_digest)
    restored = reg.rollback()
    on_cand = [r for r in inflight if r.bundle == cand_digest]
    unreadable = [r.run_id for r in on_cand if r.journal_schema not in prev_reads]
    return dict(restored=restored == prev_digest, live=restored[:12], inflight_on_candidate=len(on_cand),
                resumed_by_previous=len(on_cand) - len(unreadable),
                unreadable_by_previous=unreadable, safe=not unreadable)
