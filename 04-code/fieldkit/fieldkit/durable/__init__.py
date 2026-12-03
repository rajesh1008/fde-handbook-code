"""Durable execution, orchestration and governed tools (DE-014, gap C).

A labeled synthetic Meridian Disbursement desk (seed 14). Not a Caldwell
engagement event and not a published benchmark.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from fieldkit.durable.desk import Desk
from fieldkit.durable.engine import Clock, Engine, RunResult, replay, replay_diff
from fieldkit.durable.faults import (
    ApprovalDenied, BudgetExceeded, CrashFault, FaultSpec, InterruptFault,
    PartitionFault, PinMismatch,
)
from fieldkit.durable.govern import ApprovalToken, Budget, PinManifest
from fieldkit.durable.journal import Journal

SEED = 14
SECRET = "meridian-seed-14"
PINS = PinManifest({"engine": "de-014", "lookup_tool": "1.2.0"})
CASE = "MD-1407"
AMOUNT = 1800


def token_for(case=CASE, amount=AMOUNT, principal="adjuster", resource=None, expires=10_000, secret=SECRET):
    return ApprovalToken.issue(secret, principal, "post_payout", resource or case,
                               {"case_id": case, "amount": amount}, expires)


def make_engine(db: str, desk: Desk | None = None, faults: FaultSpec | None = None,
                budget: Budget | None = None, clock: Clock | None = None,
                pins: PinManifest | None = None, secret: str = SECRET) -> tuple[Engine, Desk]:
    desk = desk or Desk()
    eng = Engine(Journal(db), clock or Clock(0), desk, pins or PINS, secret,
                 budget=budget, faults=faults)
    return eng, desk


def _run_payout(db, faults=None, approval=None, deadline=None, engine_version="de-014",
                principal="adjuster", desk=None, clock=None, max_ticks=None) -> tuple[RunResult, Desk, Engine]:
    eng, desk = make_engine(db, desk=desk, faults=faults, clock=clock)
    approval = token_for() if approval is True else approval
    params = dict(case_id=CASE, engine_version=engine_version, principal=principal, approval=approval)
    try:
        result = eng.run("payout-1407", "payout", params, deadline=deadline, max_ticks=max_ticks)
    except CrashFault as e:
        result = RunResult("payout-1407", "crashed", "?", {}, str(e), 0)
    return result, desk, eng


def run_until_done(db, desk=None, clock=None, approval=True, **kw) -> tuple[RunResult, Desk, Engine]:
    """Resume after in-process crashes until the workflow is terminal."""
    desk = desk or Desk()
    clock = clock or Clock(0)
    approval = token_for() if approval is True else approval
    result = None
    for _ in range(40):
        eng, desk = make_engine(db, desk=desk, clock=clock, **kw)
        try:
            result = eng.run("payout-1407", "payout",
                             dict(case_id=CASE, engine_version="de-014", principal="adjuster", approval=approval),
                             deadline=kw.pop("deadline", None) if "deadline" in kw else None)
        except CrashFault:
            continue
        if result.status != "running":
            return result, desk, eng
    raise RuntimeError("did not terminate")


def crash_every_step(db_dir: str) -> dict:
    """Start, crash after each new seq, resume; count posts and final status."""
    # First, a clean run to learn the last seq.
    clean = os.path.join(db_dir, "clean.sqlite")
    r, desk, eng = run_until_done(clean)
    last = r.seq
    rows = []
    for after in range(1, last + 1):
        path = os.path.join(db_dir, f"crash-{after}.sqlite")
        d = Desk()
        # loop: run with crash_after_seq, then resume without that fault
        clock = Clock(0)
        try:
            e, d = make_engine(path, desk=d, clock=clock, faults=FaultSpec(crash_after_seq=after))
            e.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                principal="adjuster", approval=token_for()))
            status = "no-crash"
        except CrashFault:
            e2, d = make_engine(path, desk=d, clock=clock)  # same desk, same db
            res = e2.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                       principal="adjuster", approval=token_for()))
            posts = sum(1 for a, k in d.apply_calls if a == "post_payout")
            rows.append(dict(crash_after=after, status=res.status, posts=posts, amount=d.payouts.get(CASE, {}).get("amount")))
            continue
        rows.append(dict(crash_after=after, status=status, posts=None, amount=None))
    ok = all(x["status"] == "completed" and x["posts"] == 1 and x["amount"] == AMOUNT for x in rows)
    return dict(last_seq=last, clean_status=r.status, steps=rows, all_resumed_once=ok,
                payouts_on_clean=len([1 for a, k in desk.apply_calls if a == "post_payout"]))


def kill9_and_resume(db: str, after: int = 3) -> dict:
    env = os.environ.copy()
    # make fieldkit importable
    root = str(Path(__file__).resolve().parents[2])  # .../fieldkit package parent? 
    # fieldkit/durable/__init__.py -> parents[2] is fieldkit/ (the inner package)? 
    # Path: fieldkit/fieldkit/durable/__init__.py
    # parents[0]=durable, [1]=fieldkit package, [2]=fieldkit project dir (has fieldkit/ and tests/)
    proj = str(Path(__file__).resolve().parents[2])
    env["PYTHONPATH"] = proj + os.pathsep + env.get("PYTHONPATH", "")
    child = Path(__file__).with_name("kill9_child.py")
    proc = subprocess.run(
        [sys.executable, str(child), db, "payout-1407", str(after)],
        env=env, capture_output=True, text=True,
    )
    # SIGKILL usually gives returncode < 0 or 128+9
    desk = Desk()
    eng, desk = make_engine(db, desk=desk)
    res = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                principal="adjuster", approval=token_for()))
    return dict(child_returncode=proc.returncode, child_stderr=proc.stderr[-400:],
                status=res.status, payout=desk.payouts.get(CASE), notices=desk.notices.get(CASE),
                posts=sum(1 for a, k in desk.apply_calls if a == "post_payout"))


def run_lab(db_dir: str | None = None) -> dict:
    if db_dir is None:
        tmp = tempfile.TemporaryDirectory(prefix="de014-")
        db_dir = tmp.name
        keep = tmp
    else:
        keep = None
        os.makedirs(db_dir, exist_ok=True)

    out: dict = dict(seed=SEED, case=CASE, amount=AMOUNT, official="labeled synthetic, not a published benchmark")

    # 1. happy path
    r, d, e = run_until_done(os.path.join(db_dir, "happy.sqlite"))
    recorded = [x for x in (r.state.get("effects") or [])]
    reconstructed = replay(e.journal, "payout-1407")
    out["happy"] = dict(status=r.status, payout=d.payouts.get(CASE), notices=d.notices.get(CASE),
                        closed=CASE in d.closed, posts=sum(1 for a, k in d.apply_calls if a == "post_payout"),
                        replay_diff=replay_diff(recorded, reconstructed), seq=r.seq)

    # 2. crash-at-every-step
    out["crash_every_step"] = crash_every_step(db_dir)

    # 3. kill -9
    out["kill9"] = kill9_and_resume(os.path.join(db_dir, "kill9.sqlite"), after=3)

    # 4. partition then heal
    path = os.path.join(db_dir, "partition.sqlite")
    desk = Desk()
    clock = Clock(0)
    try:
        eng, desk = make_engine(path, desk=desk, clock=clock,
                                faults=FaultSpec(partition_tools=frozenset({"notify_ledger"})))
        r = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                  principal="adjuster", approval=token_for()))
        part_status = r.status
    except PartitionFault:
        part_status = "partitioned"
    eng2, desk = make_engine(path, desk=desk, clock=clock)  # healed
    r2 = eng2.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                principal="adjuster", approval=token_for()))
    out["partition"] = dict(during=part_status, after=r2.status, posts=sum(1 for a, k in desk.apply_calls if a == "post_payout"),
                            payout=desk.payouts.get(CASE), notice=desk.notices.get(CASE))

    # 5. duplicate messages
    path = os.path.join(db_dir, "dup.sqlite")
    r1, d, e = run_until_done(path)
    r2 = e.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                             principal="adjuster", approval=token_for()))
    out["duplicate"] = dict(first=r1.status, second=r2.status, second_reason=r2.reason,
                            posts=sum(1 for a, k in d.apply_calls if a == "post_payout"))

    # 6. interrupted tool
    path = os.path.join(db_dir, "interrupt.sqlite")
    desk = Desk(); clock = Clock(0)
    try:
        eng, desk = make_engine(path, desk=desk, clock=clock, faults=FaultSpec(interrupt_tool="post_payout"))
        r = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                  principal="adjuster", approval=token_for()))
        st = r.status
    except InterruptFault:
        st = "interrupted"
    eng2, desk = make_engine(path, desk=desk, clock=clock)
    r2 = eng2.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                principal="adjuster", approval=token_for()))
    out["interrupt"] = dict(during=st, after=r2.status,
                            posts=sum(1 for a, k in desk.apply_calls if a == "post_payout"),
                            payout=desk.payouts.get(CASE))

    # 7. deadline + compensation
    path = os.path.join(db_dir, "deadline.sqlite")
    desk = Desk(); clock = Clock(0)
    # jump the clock when we reach notify, past a tight deadline
    eng, desk = make_engine(path, desk=desk, clock=clock,
                            faults=FaultSpec(jump_clock_at_step="notify", jump_clock_to=50))
    r = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=token_for()),
                deadline=20)
    out["deadline"] = dict(status=r.status, reason=r.reason, payout=desk.payouts.get(CASE),
                           compensated=r.state.get("compensated"),
                           voided=desk.payouts.get(CASE, {}).get("status"))

    # 8. explicit cancel
    path = os.path.join(db_dir, "cancel.sqlite")
    eng, desk = make_engine(path, faults=FaultSpec(cancel_at_step="notify"))
    r = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=token_for()))
    out["cancel"] = dict(status=r.status, voided=desk.payouts.get(CASE, {}).get("status"),
                         compensated=r.state.get("compensated"))

    # 9. supervisor budget
    path = os.path.join(db_dir, "budget.sqlite")
    eng, desk = make_engine(path, budget=Budget(max_steps=3, max_children=1))
    r = eng.run("child-1", "child", dict(work_steps=10))
    out["budget"] = dict(status=r.status, reason=r.reason, worked=r.state.get("worked"),
                         used_steps=eng.budget.used_steps)

    # 10. deadlock
    path = os.path.join(db_dir, "deadlock.sqlite")
    jpath = path
    desk = Desk(); clock = Clock(0)
    e1, _ = make_engine(jpath, desk=desk, clock=clock)
    r1 = e1.run("w1", "deadlock", dict(locks=["A", "B"]), max_ticks=2)  # holds A, stops at lock2
    e2, _ = make_engine(jpath, desk=desk, clock=clock)
    r2 = e2.run("w2", "deadlock", dict(locks=["B", "A"]), max_ticks=2)  # holds B, stops at lock2
    r1w = e1.run("w1", "deadlock", dict(locks=["A", "B"]), max_ticks=1)  # waits for B
    r2w = e2.run("w2", "deadlock", dict(locks=["B", "A"]), max_ticks=1)  # waits for A
    r1b = e1.run("w1", "deadlock", dict(locks=["A", "B"]), max_ticks=1)  # cycle at pre_step
    r2b = e2.run("w2", "deadlock", dict(locks=["B", "A"]), max_ticks=1)
    out["deadlock"] = dict(
        w1=[r1.status, r1w.status, r1b.status, r1b.reason],
        w2=[r2.status, r2w.status, r2b.status, r2b.reason],
        cycle=e1.journal.cycle() or e2.journal.cycle(),
    )

    # 11. livelock
    path = os.path.join(db_dir, "livelock.sqlite")
    eng, desk = make_engine(path)
    r = eng.run("osc", "oscillate", dict())
    out["livelock"] = dict(status=r.status, reason=r.reason)

    # 12. pin mismatch
    path = os.path.join(db_dir, "pin.sqlite")
    r, d, e = _run_payout(path, approval=True, engine_version="wrong")
    out["pin"] = dict(status=r.status, reason=r.reason, payouts=d.payouts)

    # 13. missing approval
    path = os.path.join(db_dir, "no-appr.sqlite")
    r, d, e = _run_payout(path, approval=None)
    out["no_approval"] = dict(status=r.status, reason=r.reason, payouts=d.payouts)

    # 14. wrong-resource approval
    path = os.path.join(db_dir, "wrong-res.sqlite")
    bad = token_for(resource="MD-1408")
    r, d, e = _run_payout(path, approval=bad)
    out["wrong_resource"] = dict(status=r.status, reason=r.reason, payouts=d.payouts)

    # 15. tampered replay
    path = os.path.join(db_dir, "tamper.sqlite")
    r, d, e = run_until_done(path)
    recorded = list(r.state.get("effects") or [])
    # mutate a copy of recorded
    tampered = [dict(x) for x in recorded]
    if tampered:
        tampered[0] = dict(tampered[0], result={"amount": 9999})
    out["tamper_diff"] = replay_diff(tampered, replay(e.journal, "payout-1407"))

    if keep is not None:
        keep.cleanup()
    return out


def format_report(data: dict) -> str:
    lines = [
        "DE-014 durable execution lab — Meridian Disbursement (labeled synthetic stand-in, seed 14)",
        "Not a published benchmark and not a Caldwell engagement event.",
        f"Case {data['case']}; designed payout {data['amount']}.",
        "",
        f"Happy path: {data['happy']['status']}; posts={data['happy']['posts']}; "
        f"payout={data['happy']['payout']}; closed={data['happy']['closed']}; "
        f"replay_diff={data['happy']['replay_diff'] or '[] (empty)'}",
        f"Crash after every seq 1..{data['crash_every_step']['last_seq']}: "
        f"all_resumed_once={data['crash_every_step']['all_resumed_once']}",
        f"kill -9 child rc={data['kill9']['child_returncode']}; resume {data['kill9']['status']}; "
        f"payout={data['kill9']['payout']}",
        f"Partition then heal: during={data['partition']['during']}; after={data['partition']['after']}; "
        f"posts={data['partition']['posts']}",
        f"Duplicate start: first={data['duplicate']['first']}; second={data['duplicate']['second']} "
        f"({data['duplicate']['second_reason']}); posts={data['duplicate']['posts']}",
        f"Interrupted post_payout: during={data['interrupt']['during']}; after={data['interrupt']['after']}; "
        f"posts={data['interrupt']['posts']}",
        f"Deadline at notify: {data['deadline']['status']}; compensated={data['deadline']['compensated']}; "
        f"payout status={data['deadline']['voided']}",
        f"Explicit cancel at notify: {data['cancel']['status']}; voided={data['cancel']['voided']}",
        f"Supervisor budget: {data['budget']['status']}; {data['budget']['reason']}; "
        f"worked={data['budget']['worked']}",
        f"Deadlock: w1={data['deadlock']['w1']}; w2={data['deadlock']['w2']}; cycle={data['deadlock']['cycle']}",
        f"Livelock: {data['livelock']['status']}; {data['livelock']['reason']}",
        f"Wrong engine pin: {data['pin']['status']}; {data['pin']['reason']}; payouts={data['pin']['payouts']}",
        f"Missing approval: {data['no_approval']['status']}; {data['no_approval']['reason']}",
        f"Wrong-resource approval: {data['wrong_resource']['status']}; {data['wrong_resource']['reason']}",
        f"Tampered replay diffs: {data['tamper_diff']}",
        "All numbers are from this labeled synthetic stand-in (seed 14), not a published benchmark.",
    ]
    return "\n".join(lines)


def assemble(*args, **kwargs):
    return run_lab(*args, **kwargs)
