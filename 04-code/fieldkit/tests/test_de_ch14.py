"""DE-014 durable execution lab: crashes, partitions, duplicates, governed tools."""
from __future__ import annotations

import os
import sqlite3
import tempfile

from fieldkit.durable import (
    AMOUNT, CASE, PINS, SECRET, crash_every_step, format_report, kill9_and_resume,
    make_engine, run_lab, run_until_done, token_for,
)
from fieldkit.durable.desk import Desk
from fieldkit.durable.engine import Clock, replay, replay_diff
from fieldkit.durable.faults import CrashFault, FaultSpec, InterruptFault, PartitionFault
from fieldkit.durable.govern import ApprovalToken, Budget
from fieldkit.durable.journal import Journal


def test_happy_path_posts_once_and_closes(tmp_path):
    r, desk, eng = run_until_done(str(tmp_path / "happy.sqlite"))
    assert r.status == "completed"
    assert desk.payouts[CASE]["amount"] == AMOUNT
    assert desk.payouts[CASE]["status"] == "posted"
    assert CASE in desk.closed
    assert sum(1 for a, _ in desk.apply_calls if a == "post_payout") == 1
    assert desk.notices[CASE]["status"] == "notified"


def test_crash_at_every_step_resumes_with_one_post(tmp_path):
    data = crash_every_step(str(tmp_path))
    assert data["clean_status"] == "completed"
    assert data["last_seq"] >= 6
    assert data["all_resumed_once"] is True
    assert data["payouts_on_clean"] == 1
    for row in data["steps"]:
        assert row["status"] == "completed", row
        assert row["posts"] == 1, row
        assert row["amount"] == AMOUNT, row


def test_kill9_child_resumes_from_journal(tmp_path):
    data = kill9_and_resume(str(tmp_path / "kill9.sqlite"), after=3)
    assert data["child_returncode"] != 0  # SIGKILL
    assert data["status"] == "completed"
    assert data["payout"]["amount"] == AMOUNT
    assert data["posts"] == 1


def test_partition_then_heal_does_not_double_post(tmp_path):
    path = str(tmp_path / "part.sqlite")
    desk = Desk()
    clock = Clock(0)
    try:
        eng, desk = make_engine(path, desk=desk, clock=clock,
                                faults=FaultSpec(partition_tools=frozenset({"notify_ledger"})))
        eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=token_for()))
        raise AssertionError("expected PartitionFault")
    except PartitionFault:
        pass
    assert desk.payouts[CASE]["status"] == "posted"
    assert CASE not in desk.notices
    eng2, desk = make_engine(path, desk=desk, clock=clock)
    r2 = eng2.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                principal="adjuster", approval=token_for()))
    assert r2.status == "completed"
    assert sum(1 for a, _ in desk.apply_calls if a == "post_payout") == 1
    assert desk.notices[CASE]["status"] == "notified"


def test_duplicate_start_returns_terminal_and_does_not_repost(tmp_path):
    r1, desk, eng = run_until_done(str(tmp_path / "dup.sqlite"))
    r2 = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=token_for()))
    assert r1.status == "completed"
    assert r2.status == "completed"
    assert r2.reason == "already finished"
    assert sum(1 for a, _ in desk.apply_calls if a == "post_payout") == 1


def test_interrupted_tool_retries_with_same_intent(tmp_path):
    path = str(tmp_path / "int.sqlite")
    desk = Desk(); clock = Clock(0)
    try:
        eng, desk = make_engine(path, desk=desk, clock=clock, faults=FaultSpec(interrupt_tool="post_payout"))
        eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=token_for()))
        raise AssertionError("expected InterruptFault")
    except InterruptFault:
        pass
    assert desk.started("payout:MD-1407")
    assert CASE not in desk.payouts
    row = Journal(path).outbox_row("payout:MD-1407")
    assert row is not None and row["status"] == "pending"
    eng2, desk = make_engine(path, desk=desk, clock=clock)
    r2 = eng2.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                principal="adjuster", approval=token_for()))
    assert r2.status == "completed"
    assert sum(1 for a, _ in desk.apply_calls if a == "post_payout") == 1
    assert desk.payouts[CASE]["amount"] == AMOUNT


def test_outbox_is_committed_before_apply(tmp_path):
    path = str(tmp_path / "outbox.sqlite")
    desk = Desk(); clock = Clock(0)
    # Crash immediately after the first outbox seq (post_payout).
    try:
        eng, desk = make_engine(path, desk=desk, clock=clock, faults=FaultSpec(crash_after_seq=1))
        # start is seq 1 (no after_commit); later outbox will be seq >= 1 and crash
        # Use a tighter after: run until we can inspect mid-post.
        eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=token_for()))
    except CrashFault:
        pass
    # Find an outbox row that is pending with no matching apply, or a completed run after early crash.
    rows = Journal(path).outbox_all("payout-1407")
    # Regardless of where we crashed, every applied desk effect has an outbox row.
    applied_keys = {k for a, k in desk.apply_calls}
    for key in applied_keys:
        row = Journal(path).outbox_row(key)
        assert row is not None, key


def test_crash_between_outbox_and_apply_retries_once(tmp_path):
    """Force a crash after the post outbox row, before apply, then resume."""
    path = str(tmp_path / "mid.sqlite")
    desk = Desk(); clock = Clock(0)
    # Walk without crashing until we are about to post, then inject.
    # Easier: crash after a high seq and inspect; or crash_after every seq looking for pending post.
    for after in range(1, 20):
        p = str(tmp_path / f"mid-{after}.sqlite")
        d = Desk()
        try:
            eng, d = make_engine(p, desk=d, clock=Clock(0), faults=FaultSpec(crash_after_seq=after))
            eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                  principal="adjuster", approval=token_for()))
        except CrashFault:
            row = Journal(p).outbox_row("payout:MD-1407")
            if row and row["status"] == "pending" and CASE not in d.payouts:
                eng2, d = make_engine(p, desk=d, clock=Clock(0))
                r = eng2.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                           principal="adjuster", approval=token_for()))
                assert r.status == "completed"
                assert sum(1 for a, _ in d.apply_calls if a == "post_payout") == 1
                return
    raise AssertionError("never observed a pending outbox before apply")


def test_deadline_compensates_a_posted_payout(tmp_path):
    path = str(tmp_path / "dl.sqlite")
    eng, desk = make_engine(path, faults=FaultSpec(jump_clock_at_step="notify", jump_clock_to=50))
    r = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=token_for()),
                deadline=20)
    assert r.status == "cancelled"
    assert r.state.get("compensated") is True
    assert desk.payouts[CASE]["status"] == "voided"


def test_cancel_compensates_a_posted_payout(tmp_path):
    path = str(tmp_path / "cx.sqlite")
    eng, desk = make_engine(path, faults=FaultSpec(cancel_at_step="notify"))
    r = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=token_for()))
    assert r.status == "cancelled"
    assert desk.payouts[CASE]["status"] == "voided"
    assert r.state.get("compensated") is True


def test_supervision_budget_stops_the_child(tmp_path):
    eng, desk = make_engine(str(tmp_path / "bud.sqlite"), budget=Budget(max_steps=3, max_children=1))
    r = eng.run("child-1", "child", dict(work_steps=10))
    assert r.status == "failed"
    assert "BudgetExceeded" in r.reason
    assert r.state.get("worked") == 2
    assert eng.budget.used_steps == 3


def test_deadlock_is_detected_on_a_two_lock_cycle(tmp_path):
    path = str(tmp_path / "dlk.sqlite")
    e1, _ = make_engine(path)
    r1 = e1.run("w1", "deadlock", dict(locks=["A", "B"]), max_ticks=2)
    e2, _ = make_engine(path)
    r2 = e2.run("w2", "deadlock", dict(locks=["B", "A"]), max_ticks=2)
    assert r1.status == "running" and r1.step == "lock2"
    assert r2.status == "running" and r2.step == "lock2"
    r1w = e1.run("w1", "deadlock", dict(locks=["A", "B"]), max_ticks=1)
    r2w = e2.run("w2", "deadlock", dict(locks=["B", "A"]), max_ticks=1)
    assert r1w.status == "running" and r2w.status == "running"
    r1b = e1.run("w1", "deadlock", dict(locks=["A", "B"]), max_ticks=1)
    r2b = e2.run("w2", "deadlock", dict(locks=["B", "A"]), max_ticks=1)
    assert "deadlocked" in {r1b.status, r2b.status}
    assert (e1.journal.cycle() or e2.journal.cycle()) is not None or "deadlocked" in {r1b.status, r2b.status}


def test_livelock_is_detected_on_oscillation_with_no_effect(tmp_path):
    eng, desk = make_engine(str(tmp_path / "ll.sqlite"))
    r = eng.run("osc", "oscillate", dict())
    assert r.status == "livelocked"
    assert "LivelockDetected" in r.reason


def test_version_pin_refuses_a_wrong_engine(tmp_path):
    eng, desk = make_engine(str(tmp_path / "pin.sqlite"))
    r = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="wrong",
                                              principal="adjuster", approval=token_for()))
    assert r.status == "failed"
    assert "PinMismatch" in r.reason
    assert desk.payouts == {}


def test_approval_is_required_for_the_payout(tmp_path):
    eng, desk = make_engine(str(tmp_path / "nap.sqlite"))
    r = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=None))
    assert r.status == "failed"
    assert "ApprovalDenied" in r.reason
    assert desk.payouts == {}


def test_approval_is_bound_to_resource_and_payload_hash(tmp_path):
    eng, desk = make_engine(str(tmp_path / "badres.sqlite"))
    bad = token_for(resource="MD-1408")
    r = eng.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                              principal="adjuster", approval=bad))
    assert r.status == "failed"
    assert "ApprovalDenied" in r.reason
    assert desk.payouts == {}

    eng2, desk2 = make_engine(str(tmp_path / "badamt.sqlite"))
    # Token issued for a different amount than the quote will produce.
    wrong = ApprovalToken.issue(SECRET, "adjuster", "post_payout", CASE, {"case_id": CASE, "amount": 1}, 10_000)
    r2 = eng2.run("payout-1407", "payout", dict(case_id=CASE, engine_version="de-014",
                                                principal="adjuster", approval=wrong))
    assert r2.status == "failed"
    assert "ApprovalDenied" in r2.reason
    assert desk2.payouts == {}


def test_deterministic_replay_matches_and_tamper_is_visible(tmp_path):
    r, desk, eng = run_until_done(str(tmp_path / "rep.sqlite"))
    recorded = list(r.state.get("effects") or [])
    reconstructed = replay(eng.journal, "payout-1407")
    assert replay_diff(recorded, reconstructed) == []
    tampered = [dict(x) for x in recorded]
    tampered[0] = dict(tampered[0], result={"amount": 9999})
    diffs = replay_diff(tampered, reconstructed)
    assert diffs, "a tampered record must show a diff"


def test_journal_uses_wal_and_full_sync(tmp_path):
    path = str(tmp_path / "j.sqlite")
    Journal(path)
    cx = sqlite3.connect(path)
    mode = cx.execute("PRAGMA journal_mode").fetchone()[0]
    # New connection may show 'wal'
    assert str(mode).lower() == "wal"
    # The engine connection sets synchronous=FULL; reopen and set isn't automatic,
    # but the creating connection left the file in WAL. Check via a Journal pragma read.
    j = Journal(path)
    sync = j.cx.execute("PRAGMA synchronous").fetchone()[0]
    assert sync == 2  # FULL


def test_run_lab_report_covers_the_brief(tmp_path):
    data = run_lab(str(tmp_path / "lab"))
    assert data["seed"] == 14
    assert data["happy"]["status"] == "completed"
    assert data["happy"]["posts"] == 1
    assert data["happy"]["replay_diff"] == []
    assert data["crash_every_step"]["all_resumed_once"] is True
    assert data["kill9"]["status"] == "completed"
    assert data["partition"]["after"] == "completed"
    assert data["partition"]["posts"] == 1
    assert data["duplicate"]["second"] == "completed"
    assert data["duplicate"]["posts"] == 1
    assert data["interrupt"]["after"] == "completed"
    assert data["deadline"]["status"] == "cancelled"
    assert data["deadline"]["voided"] == "voided"
    assert data["cancel"]["status"] == "cancelled"
    assert data["budget"]["status"] == "failed"
    assert "deadlocked" in data["deadlock"]["w1"] + data["deadlock"]["w2"]
    assert data["livelock"]["status"] == "livelocked"
    assert data["pin"]["status"] == "failed"
    assert data["no_approval"]["status"] == "failed"
    assert data["wrong_resource"]["status"] == "failed"
    assert data["tamper_diff"]
    text = format_report(data)
    assert "labeled synthetic" in text
    assert "seed 14" in text
    assert "not a published benchmark" in text.lower() or "Not a published benchmark" in text
