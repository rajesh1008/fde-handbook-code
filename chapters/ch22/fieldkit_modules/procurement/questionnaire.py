"""Enterprise procurement questionnaire and evidence-dependency evaluator.

Models buying centers, technical due-diligence questions, evidence freshness,
cross-team dependencies, and critical-path wait time separating contract signature
from actual deployment authorization.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fieldkit.security import is_person


@dataclass(frozen=True)
class BuyingCenter:
    role: str              # e.g. "Procurement", "InfoSec", "Model Risk", "Legal", "Enterprise Architecture"
    approver: str          # named customer individual
    delegated_scope: str   # what this role can authorize
    turnaround_days: int   # expected review latency in calendar days


@dataclass(frozen=True)
class EvidenceItem:
    eid: str
    title: str
    producer: str          # vendor or customer team
    produced_day: int | None
    max_age_days: int
    verified: bool = True
    digest: str = ""


@dataclass(frozen=True)
class QuestionItem:
    qid: str
    buying_center: str
    prompt: str
    required_evidence: tuple[str, ...]
    depends_on: tuple[str, ...] = ()
    gate_target: str = "contract_signature"  # "contract_signature" or "deployment_authorization"
    answered_by: str = ""
    verbal_only: bool = False


@dataclass
class QuestionnaireReport:
    eval_day: int
    total_questions: int
    ready_questions: int
    blocked_questions: list[tuple[str, str]]
    findings: list[tuple[str, str, str]]  # (code, item_id, detail)
    critical_path_days: int
    contract_ready: bool
    deployment_ready: bool


def _detect_cycle(questions: dict[str, QuestionItem]) -> list[str]:
    state: dict[str, int] = {}
    cycle: list[str] = []

    def dfs(qid: str, path: list[str]) -> bool:
        state[qid] = 1
        for dep in questions[qid].depends_on:
            if dep not in questions:
                continue
            if state.get(dep, 0) == 1:
                idx = path.index(dep)
                cycle.extend(path[idx:] + [dep])
                return True
            if state.get(dep, 0) == 0 and dfs(dep, path + [dep]):
                return True
        state[qid] = 2
        return False

    for qid in questions:
        if state.get(qid, 0) == 0:
            if dfs(qid, [qid]):
                break
    return cycle


def evaluate_questionnaire(
    centers: list[BuyingCenter],
    evidence: list[EvidenceItem],
    questions: list[QuestionItem],
    eval_day: int,
) -> QuestionnaireReport:
    """Validate procurement questionnaire evidence, ownership, staleness, and dependency DAG."""
    by_center = {c.role: c for c in centers}
    by_ev = {e.eid: e for e in evidence}
    by_q = {q.qid: q for q in questions}
    findings: list[tuple[str, str, str]] = []
    blocked: list[tuple[str, str]] = []

    # Check buying-center authority naming
    for c in centers:
        if not is_person(c.approver):
            findings.append(("PQ1_NO_APPROVER", c.role, f"buying center '{c.role}' has no named approver"))
        if c.turnaround_days < 0:
            findings.append(("PQ2_BAD_LATENCY", c.role, f"negative turnaround_days {c.turnaround_days}"))

    # Check dependency cycles
    cyc = _detect_cycle(by_q)
    if cyc:
        findings.append(("PQ3_DEPENDENCY_CYCLE", cyc[0], "cycle: " + " -> ".join(cyc)))

    q_blocked_set: set[str] = set()
    for q in questions:
        q_issues: list[str] = []
        if q.buying_center not in by_center:
            msg = f"unknown buying center '{q.buying_center}'"
            findings.append(("PQ4_UNKNOWN_CENTER", q.qid, msg))
            q_issues.append(msg)
        if q.verbal_only:
            msg = "verbal assurance offered instead of technical evidence"
            findings.append(("PQ5_VERBAL_ASSURANCE", q.qid, msg))
            q_issues.append(msg)
        if not is_person(q.answered_by):
            msg = "answer has no named engineering owner"
            findings.append(("PQ6_UNNAMED_OWNER", q.qid, msg))
            q_issues.append(msg)
        for dep in q.depends_on:
            if dep not in by_q:
                msg = f"depends on missing question '{dep}'"
                findings.append(("PQ7_MISSING_DEP", q.qid, msg))
                q_issues.append(msg)
        if not q.required_evidence:
            msg = "no evidence artifact linked to question"
            findings.append(("PQ8_NO_EVIDENCE_LINK", q.qid, msg))
            q_issues.append(msg)
        for eid in q.required_evidence:
            ev = by_ev.get(eid)
            if ev is None:
                msg = f"missing required evidence '{eid}'"
                findings.append(("PQ9_MISSING_EVIDENCE", q.qid, msg))
                q_issues.append(msg)
                continue
            if ev.produced_day is None:
                msg = f"evidence '{eid}' has not been produced"
                findings.append(("PQ10_UNPRODUCED_EVIDENCE", q.qid, msg))
                q_issues.append(msg)
            elif eval_day - ev.produced_day > ev.max_age_days:
                age = eval_day - ev.produced_day
                msg = f"evidence '{eid}' is stale ({age}d > {ev.max_age_days}d limit)"
                findings.append(("PQ11_STALE_EVIDENCE", q.qid, msg))
                q_issues.append(msg)
            if not ev.verified:
                msg = f"evidence '{eid}' is unverified draft"
                findings.append(("PQ12_UNVERIFIED_EVIDENCE", q.qid, msg))
                q_issues.append(msg)
        if q_issues:
            q_blocked_set.add(q.qid)
            blocked.append((q.qid, "; ".join(q_issues)))

    # Propagate upstream dependency blocks
    changed = True
    while changed and not cyc:
        changed = False
        for q in questions:
            if q.qid in q_blocked_set:
                continue
            bad_deps = [d for d in q.depends_on if d in q_blocked_set]
            if bad_deps:
                q_blocked_set.add(q.qid)
                msg = f"blocked by upstream question(s): {', '.join(bad_deps)}"
                findings.append(("PQ13_UPSTREAM_BLOCKED", q.qid, msg))
                blocked.append((q.qid, msg))
                changed = True

    # Critical-path latency across the dependency DAG (0 if cycle)
    memo: dict[str, int] = {}

    def path_days(qid: str) -> int:
        if qid in memo:
            return memo[qid]
        q = by_q[qid]
        own = by_center[q.buying_center].turnaround_days if q.buying_center in by_center else 0
        up = max((path_days(d) for d in q.depends_on if d in by_q), default=0)
        memo[qid] = own + up
        return memo[qid]

    crit = 0 if cyc else max((path_days(q.qid) for q in questions), default=0)

    contract_qs = [q for q in questions if q.gate_target == "contract_signature"]
    deploy_qs = [q for q in questions if q.gate_target == "deployment_authorization"]
    contract_ready = not cyc and all(q.qid not in q_blocked_set for q in contract_qs)
    deployment_ready = contract_ready and all(q.qid not in q_blocked_set for q in deploy_qs)

    return QuestionnaireReport(
        eval_day=eval_day,
        total_questions=len(questions),
        ready_questions=len(questions) - len(q_blocked_set),
        blocked_questions=blocked,
        findings=findings,
        critical_path_days=crit,
        contract_ready=contract_ready,
        deployment_ready=deployment_ready,
    )
