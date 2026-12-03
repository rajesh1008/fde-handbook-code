"""A labeled synthetic two-round usability study of an in-suite claims card (case UX-1321, seed 21).

The stand-in insurer is Wrenfield Mutual; the card follows the surface-and-brain pattern of Chapter 13. The
design has twelve hidden problems, each tied to a task, with a severity (1 cosmetic to 4 blocks the task) and
a chance that one participant runs into it. Round 1 tests six adjusters; the team fixes what round 1 found at
severity 3 or 4 (and two minor problems), and round 2 tests six different adjusters on the revised card, which
also carries one new problem introduced by a fix. Two evaluators code the think-aloud sessions independently.
Because the hidden truth is known here, the lab can show what a real study cannot: how many problems were
never seen, and how optimistic the study's own estimate of L is."""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from . import stats, sus

SEED = 21
TASKS = ["T1", "T2", "T3", "T4", "T5", "T6", "T7"]
BASE_S = {"T1": 40, "T2": 25, "T3": 30, "T4": 95, "T5": 70, "T6": 45, "T7": 35}   # stand-in seconds
CRITICAL = ["T1", "T2", "T3", "T4", "T5"]


@dataclass(frozen=True)
class Problem:
    pid: str
    task: str
    severity: int
    p_hit: float
    text: str


PROBLEMS = [
    Problem("UP-01", "T2", 4, 0.50, "partial-answer banner read as decoration; status taken as current"),
    Problem("UP-02", "T4", 4, 0.35, "draft sent to the team queue, not the named approver, when the approver field is left at its default"),
    Problem("UP-03", "T3", 3, 0.45, "source chip too small to find; participants searched the claims system instead"),
    Problem("UP-04", "T5", 3, 0.40, "fallback card names no route to the record; participants waited for the assistant"),
    Problem("UP-05", "T7", 3, 0.30, "hand-off opens the claims system on its home page, not on the claim"),
    Problem("UP-06", "T6", 2, 0.35, "wrong-fact control has no label; read as 'dismiss'"),
    Problem("UP-07", "T1", 2, 0.25, "blocking rule shown as a code (V-118) without its meaning"),
    Problem("UP-08", "T4", 2, 0.20, "reserve amount accepts '15k' and silently stores 15"),
    Problem("UP-09", "T1", 1, 0.30, "deductible and limit share one line"),
    Problem("UP-10", "T3", 2, 0.06, "policy record opens in a second window behind the suite"),
    Problem("UP-11", "T5", 1, 0.05, "fallback card wording differs from the help page"),
    Problem("UP-12", "T6", 3, 0.04, "report form drops the turn's audit id when the card is refreshed"),
]
NEW_IN_V2 = Problem("UP-13", "T4", 2, 0.30, "new approver field placed after the send control; two participants sent before choosing")


@dataclass
class Session:
    participant: str
    hits: set
    success: dict
    times: dict
    sus_answers: tuple
    coded_a: set
    coded_b: set


def _sus_answers(rng: random.Random, n_major: int, n_minor: int) -> tuple:
    # latent agreement with the positive statements falls with the problems a participant ran into
    level = 4.2 - 0.45 * n_major - 0.15 * n_minor + rng.gauss(0, 0.30)
    out = []
    for i in range(1, 11):
        x = level + rng.gauss(0, 0.45)
        pos = max(1, min(5, round(x)))
        out.append(pos if i % 2 == 1 else 6 - pos)
    return tuple(out)


def run_round(design: list[Problem], n: int, label: str, rng: random.Random,
              p_code_a: float = 0.80, p_code_b: float = 0.65) -> list[Session]:
    out = []
    for k in range(1, n + 1):
        hits = {p.pid for p in design if rng.random() < p.p_hit}
        hit_p = [p for p in design if p.pid in hits]
        success, times = {}, {}
        for t in TASKS:
            sev = [p.severity for p in hit_p if p.task == t]
            ok = not (4 in sev or (3 in sev and rng.random() < 0.5))
            success[t] = ok
            slow = 1 + 0.6 * sev.count(3) + 0.25 * sev.count(2) + 0.1 * sev.count(1)
            times[t] = BASE_S[t] * slow * math.exp(rng.gauss(0, 0.30))
        n_major = sum(p.severity >= 3 for p in hit_p)
        ans = _sus_answers(rng, n_major, len(hit_p) - n_major)
        coded_a = {h for h in sorted(hits) if rng.random() < p_code_a}
        coded_b = {h for h in sorted(hits) if rng.random() < p_code_b}
        out.append(Session(f"{label}-P{k}", hits, success, times, ans, coded_a, coded_b))
    return out


def summarize(sessions: list[Session], design: list[Problem]) -> dict:
    n = len(sessions)
    task = {}
    for t in TASKS:
        x = sum(s.success[t] for s in sessions)
        task[t] = dict(x=x, n=n, aw=stats.adjusted_wald(x, n), wald=stats.wald(x, n),
                       time=stats.geo_mean_ci([s.times[t] for s in sessions]))
    scores = [sus.score(s.sus_answers) for s in sessions]
    seen_a = set().union(*(s.coded_a for s in sessions)); seen_b = set().union(*(s.coded_b for s in sessions))
    hit_any = set().union(*(s.hits for s in sessions))
    coded = seen_a | seen_b
    matrix = {s.participant: (s.coded_a | s.coded_b) for s in sessions}
    L_hat = stats.estimate_L(matrix)
    sev = {p.pid: p.severity for p in design}
    true_L = sum(p.p_hit for p in design) / len(design)
    return dict(n=n, task=task, sus=scores, sus_ci=stats.mean_ci(scores), seen_a=seen_a, seen_b=seen_b,
                coded=coded, hit_any=hit_any, agreement=stats.any_two_agreement(seen_a, seen_b),
                L_hat=L_hat, true_L=true_L, design=[p.pid for p in design],
                never_seen=sorted(p.pid for p in design if p.pid not in coded),
                hit_not_coded=sorted(hit_any - coded),
                open_major=sorted(pid for pid in [p.pid for p in design] if sev[pid] >= 3))


def fixes(found: set[str]) -> set[str]:
    """The team's rule: fix every found problem at severity 3 or 4, plus the two cheapest minor ones."""
    by = {p.pid: p for p in PROBLEMS}
    major = {pid for pid in found if by[pid].severity >= 3}
    minor = sorted(pid for pid in found if by[pid].severity <= 2)[:2]
    return major | set(minor)


def run(seed: int = SEED, n1: int = 6, n2: int = 6) -> dict:
    rng = random.Random(seed)
    s1 = run_round(PROBLEMS, n1, "R1", rng)
    r1 = summarize(s1, PROBLEMS)
    fixed = fixes(r1["coded"])
    v2 = [p for p in PROBLEMS if p.pid not in fixed] + [NEW_IN_V2]
    s2 = run_round(v2, n2, "R2", rng)
    r2 = summarize(s2, v2)
    gate_open = sorted(pid for pid in r2["coded"] if {p.pid: p for p in v2}[pid].severity >= 3)
    critical_ok = all(r2["task"][t]["x"] >= n2 - 1 for t in CRITICAL)
    return dict(r1=r1, r2=r2, fixed=sorted(fixed), v2=[p.pid for p in v2], sessions1=s1, sessions2=s2,
                gate_open=gate_open, critical_ok=critical_ok,
                gate="pass" if not gate_open and critical_ok else "hold",
                latent_major_v2=sorted(p.pid for p in v2 if p.severity >= 3))
