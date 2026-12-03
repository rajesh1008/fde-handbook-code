"""Formal Five-Gate State Machine and Executable Validator (Chapter 22, DE-023).

Preserves the five ordered gates of fieldkit.gates:
  Architecture Review -> Build Complete -> Shadow Exit -> Model-Risk Approval -> Live Stable

Adds formal state transitions, delegated authority validation, evidence-freshness TTL,
conditional-approval expiration, gate revocation, change-triggered reapproval,
versioned evidence-pack digests, and continuous-delivery envelope verification.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from fieldkit.gates import GATES
from fieldkit.security import is_person

ALLOWED_STATES = (
    "NOT_STARTED",
    "IN_REVIEW",
    "BLOCKED",
    "PASSED",
    "PASSED_WITH_CONDITIONS",
    "EXPIRED",
    "REVOKED",
    "REAPPROVAL_REQUIRED",
)

# Maps a change classification to which gates become invalidated and require reapproval.
# "within_approved_envelope" permits continuous delivery without reopening prior gates.
CHANGE_IMPACTS: dict[str, tuple[str, ...]] = {
    "within_approved_envelope": (),
    "prompt_or_threshold_tuning": ("Shadow Exit", "Live Stable"),
    "model_version_swap": ("Build Complete", "Shadow Exit", "Model-Risk Approval", "Live Stable"),
    "new_write_tool_or_connector": ("Architecture Review", "Build Complete", "Shadow Exit", "Model-Risk Approval", "Live Stable"),
    "data_egress_or_residency_change": ("Architecture Review", "Build Complete", "Shadow Exit", "Model-Risk Approval", "Live Stable"),
}


@dataclass(frozen=True)
class AuthorityRule:
    gate: str
    authorized_roles: tuple[str, ...]
    authorized_signers: tuple[str, ...]
    max_evidence_age_days: int
    customer_must_sign: bool = True


@dataclass(frozen=True)
class EvidencePack:
    pack_id: str
    version: str
    gate: str
    produced_day: int
    artifacts: tuple[tuple[str, str], ...]   # (artifact_name, content_hash_or_ref)
    customer_measured: bool = True

    @property
    def digest(self) -> str:
        payload = f"{self.pack_id}|{self.version}|{self.gate}|{self.produced_day}|" + "|".join(
            f"{k}:{v}" for k, v in sorted(self.artifacts)
        )
        return hashlib.sha256(payload.encode()).hexdigest()[:16]


@dataclass
class Condition:
    cid: str
    text: str
    owner: str
    due_day: int | None
    closed_day: int | None = None


@dataclass(frozen=True)
class ResidualRiskItem:
    rid: str
    text: str
    accepted_by: str
    accepted_day: int | None
    review_day: int | None
    control: str


@dataclass(frozen=True)
class GateAttempt:
    gate: str
    eval_day: int
    approver: str
    approver_role: str
    approver_org: str                # "customer" or "vendor"
    pack: EvidencePack
    criteria_passed: bool
    conditions: tuple[Condition, ...] = ()
    residual_risks: tuple[ResidualRiskItem, ...] = ()


@dataclass(frozen=True)
class ChangeEvent:
    change_id: str
    day: int
    change_class: str
    description: str
    author: str
    within_envelope_evidence: str = ""


@dataclass
class GateNode:
    gate: str
    state: str = "NOT_STARTED"
    decided_day: int | None = None
    approver: str = ""
    pack_digest: str = ""
    pack_version: str = ""
    conditions: list[Condition] = field(default_factory=list)
    residual_risks: list[ResidualRiskItem] = field(default_factory=list)
    rejection_reasons: list[str] = field(default_factory=list)
    history: list[tuple[int, str, str]] = field(default_factory=list)


class FiveGateStateMachine:
    """Executable state machine enforcing ordered, customer-owned, evidence-backed deployment gates."""

    def __init__(self, customer: str, authority_rules: list[AuthorityRule]):
        self.customer = customer
        self.rules: dict[str, AuthorityRule] = {r.gate: r for r in authority_rules}
        for g in GATES:
            if g not in self.rules:
                raise ValueError(f"missing AuthorityRule for gate '{g}'")
        self.nodes: dict[str, GateNode] = {g: GateNode(gate=g) for g in GATES}
        self.change_log: list[tuple[int, str, str, list[str]]] = []

    def _is_valid_pass(self, state: str) -> bool:
        return state in ("PASSED", "PASSED_WITH_CONDITIONS")

    def _set_state(self, gate: str, new_state: str, day: int, note: str) -> None:
        assert new_state in ALLOWED_STATES, new_state
        node = self.nodes[gate]
        node.state = new_state
        node.history.append((day, new_state, note))

    def evaluate_expirations(self, current_day: int) -> list[tuple[str, str]]:
        """Expire any PASSED_WITH_CONDITIONS gate whose open condition or residual risk passed due/review day."""
        expired: list[tuple[str, str]] = []
        for g in GATES:
            node = self.nodes[g]
            if node.state != "PASSED_WITH_CONDITIONS":
                continue
            overdue_conds = [
                c.cid for c in node.conditions
                if c.closed_day is None and c.due_day is not None and current_day > c.due_day
            ]
            overdue_risks = [
                r.rid for r in node.residual_risks
                if r.review_day is not None and current_day > r.review_day
            ]
            if overdue_conds or overdue_risks:
                reason = []
                if overdue_conds:
                    reason.append("expired conditions: " + ", ".join(overdue_conds))
                if overdue_risks:
                    reason.append("overdue residual-risk reviews: " + ", ".join(overdue_risks))
                detail = "; ".join(reason)
                self._set_state(g, "EXPIRED", current_day, detail)
                expired.append((g, detail))
                # Cascade downstream passed gates to REAPPROVAL_REQUIRED
                idx = GATES.index(g)
                for dg in GATES[idx + 1:]:
                    if self._is_valid_pass(self.nodes[dg].state):
                        self._set_state(dg, "REAPPROVAL_REQUIRED", current_day, f"upstream gate '{g}' expired")
        return expired

    def close_condition(self, gate: str, cid: str, closed_day: int) -> bool:
        """Close an open condition; if all conditions close on a PASSED_WITH_CONDITIONS gate, promote to PASSED."""
        node = self.nodes[gate]
        found = False
        for c in node.conditions:
            if c.cid == cid:
                c.closed_day = closed_day
                found = True
        if found and node.state == "PASSED_WITH_CONDITIONS":
            if all(c.closed_day is not None for c in node.conditions):
                self._set_state(gate, "PASSED", closed_day, f"all conditions closed (last: {cid})")
        return found

    def submit(self, attempt: GateAttempt) -> tuple[bool, str, list[str]]:
        """Validate a gate submission; reject on any authority, order, freshness, condition, or residual-risk flaw."""
        if attempt.gate not in GATES:
            raise ValueError(f"unknown gate '{attempt.gate}'")

        # First evaluate any expirations as of eval_day
        self.evaluate_expirations(attempt.eval_day)

        rule = self.rules[attempt.gate]
        node = self.nodes[attempt.gate]
        rejects: list[str] = []

        # 1. Ordered gate dependencies
        idx = GATES.index(attempt.gate)
        for prev in GATES[:idx]:
            if not self._is_valid_pass(self.nodes[prev].state):
                rejects.append(f"OUT_OF_ORDER: earlier gate '{prev}' is {self.nodes[prev].state}")

        # 2. Approver identity and delegated authority
        if not is_person(attempt.approver):
            rejects.append("MISSING_APPROVER: approver must be a named individual")
        if rule.customer_must_sign and attempt.approver_org.lower() != "customer":
            rejects.append(f"WRONG_ORG: gate '{attempt.gate}' must be signed by customer, not '{attempt.approver_org}'")
        if attempt.approver_role not in rule.authorized_roles:
            rejects.append(
                f"OUTSIDE_DELEGATED_AUTHORITY: role '{attempt.approver_role}' not in {rule.authorized_roles}"
            )
        if rule.authorized_signers and attempt.approver not in rule.authorized_signers:
            rejects.append(
                f"UNAUTHORIZED_SIGNER: '{attempt.approver}' is not in delegated signer roster for '{attempt.gate}'"
            )

        # 3. Evidence pack gate match, contents, and freshness
        if attempt.pack.gate != attempt.gate:
            rejects.append(f"PACK_GATE_MISMATCH: pack is for '{attempt.pack.gate}', not '{attempt.gate}'")
        if not attempt.pack.artifacts:
            rejects.append("EMPTY_EVIDENCE_PACK: evidence pack contains zero artifacts")
        if not attempt.pack.customer_measured and attempt.gate in ("Shadow Exit", "Live Stable"):
            rejects.append("NON_CUSTOMER_EVIDENCE: outcome gates require customer-measured evidence")
        age = attempt.eval_day - attempt.pack.produced_day
        if age < 0:
            rejects.append(f"FUTURE_EVIDENCE: pack produced day {attempt.pack.produced_day} > eval day {attempt.eval_day}")
        elif age > rule.max_evidence_age_days:
            rejects.append(
                f"STALE_EVIDENCE: pack age {age}d exceeds {rule.max_evidence_age_days}d limit for '{attempt.gate}'"
            )

        # 4. Technical exit criteria
        if not attempt.criteria_passed:
            rejects.append("CRITERIA_NOT_MET: exit criteria did not pass")

        # 5. Conditions must be owned and have a valid expiry day
        for c in attempt.conditions:
            if not is_person(c.owner):
                rejects.append(f"UNOWNED_CONDITION: condition '{c.cid}' lacks a named owner")
            if c.due_day is None or c.due_day <= attempt.eval_day:
                rejects.append(f"INVALID_CONDITION_EXPIRY: condition '{c.cid}' needs due_day > eval_day")

        # 6. Residual risks must be explicitly accepted by a named person with review day and control
        for r in attempt.residual_risks:
            if not is_person(r.accepted_by):
                rejects.append(f"UNACCEPTED_RESIDUAL_RISK: '{r.rid}' has no named acceptor")
            if r.accepted_day is None or r.review_day is None or r.review_day <= attempt.eval_day:
                rejects.append(f"RESIDUAL_RISK_SCHEDULE: '{r.rid}' missing accepted_day or future review_day")
            if not r.control.strip():
                rejects.append(f"RESIDUAL_RISK_NO_CONTROL: '{r.rid}' names no compensating control")

        node.rejection_reasons = rejects
        if rejects:
            self._set_state(attempt.gate, "BLOCKED", attempt.eval_day, "; ".join(rejects))
            return False, "BLOCKED", rejects

        new_state = "PASSED_WITH_CONDITIONS" if attempt.conditions else "PASSED"
        node.decided_day = attempt.eval_day
        node.approver = attempt.approver
        node.pack_digest = attempt.pack.digest
        node.pack_version = attempt.pack.version
        node.conditions = [
            Condition(c.cid, c.text, c.owner, c.due_day, c.closed_day) for c in attempt.conditions
        ]
        node.residual_risks = list(attempt.residual_risks)
        self._set_state(
            attempt.gate,
            new_state,
            attempt.eval_day,
            f"signed by {attempt.approver} ({attempt.approver_role}), pack {attempt.pack.version}#{attempt.pack.digest}",
        )
        return True, new_state, []

    def revoke_gate(self, gate: str, day: int, revoked_by: str, reason: str) -> list[str]:
        """Revoke an approved gate and cascade downstream passed gates to REAPPROVAL_REQUIRED."""
        if gate not in GATES:
            raise ValueError(f"unknown gate '{gate}'")
        if not is_person(revoked_by):
            raise ValueError("revoked_by must be a named person")
        affected: list[str] = [gate]
        self._set_state(gate, "REVOKED", day, f"revoked by {revoked_by}: {reason}")
        idx = GATES.index(gate)
        for dg in GATES[idx + 1:]:
            if self._is_valid_pass(self.nodes[dg].state):
                self._set_state(dg, "REAPPROVAL_REQUIRED", day, f"upstream gate '{gate}' revoked")
                affected.append(dg)
        return affected

    def apply_change(self, event: ChangeEvent) -> dict:
        """Apply a system change; permit continuous delivery if inside envelope, else invalidate affected gates."""
        if event.change_class not in CHANGE_IMPACTS:
            raise ValueError(f"unknown change_class '{event.change_class}'")
        targets = CHANGE_IMPACTS[event.change_class]
        invalidated: list[str] = []
        if not targets:
            if not event.within_envelope_evidence.strip():
                # Refuse unverified envelope claim: conservatively require Shadow Exit + Live Stable reapproval
                targets = ("Shadow Exit", "Live Stable")
                note = f"{event.change_id}: missing within-envelope proof; reapproval forced"
            else:
                note = f"{event.change_id}: continuous delivery permitted within approved envelope ({event.within_envelope_evidence})"
                self.change_log.append((event.day, event.change_id, event.change_class, []))
                return {"continuous_delivery_allowed": True, "invalidated_gates": [], "note": note}
        else:
            note = f"{event.change_id} ({event.change_class}): {event.description}"

        for g in targets:
            if self._is_valid_pass(self.nodes[g].state):
                self._set_state(g, "REAPPROVAL_REQUIRED", event.day, note)
                invalidated.append(g)
        self.change_log.append((event.day, event.change_id, event.change_class, invalidated))
        return {"continuous_delivery_allowed": False, "invalidated_gates": invalidated, "note": note}

    def snapshot(self) -> list[dict]:
        """Return ordered status of all five gates."""
        return [
            {
                "gate": g,
                "state": self.nodes[g].state,
                "decided_day": self.nodes[g].decided_day,
                "approver": self.nodes[g].approver,
                "pack_version": self.nodes[g].pack_version,
                "pack_digest": self.nodes[g].pack_digest,
                "open_conditions": sum(1 for c in self.nodes[g].conditions if c.closed_day is None),
            }
            for g in GATES
        ]

    @property
    def production_authorized(self) -> bool:
        return all(self._is_valid_pass(self.nodes[g].state) for g in GATES[:4])
