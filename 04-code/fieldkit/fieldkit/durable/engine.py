"""Durable workflow engine: checkpoint, resume, outbox, deadlines, cancel.

Protocol of a step: the journal and the outbox row are committed first; the
external side effect is applied second. A crash between the two is retried
with the same intent key. Labeled synthetic; not a production executor.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

from fieldkit.durable.faults import (
    ApprovalDenied, BudgetExceeded, Cancelled, CrashFault, DeadlineExceeded,
    DeadlockDetected, FaultSpec, InterruptFault, KillRequested, LivelockDetected,
    PartitionFault, PinMismatch,
)
from fieldkit.durable.govern import ApprovalToken, Budget, LivelockWatch, PinManifest, payload_hash
from fieldkit.durable.journal import Journal


class Clock:
    def __init__(self, t: int = 0) -> None:
        self.t = t

    def now(self) -> int:
        return self.t

    def advance(self, dt: int = 1) -> int:
        self.t += dt
        return self.t


def state_hash(state: dict) -> str:
    return hashlib.sha256(json.dumps(state, sort_keys=True, default=str).encode()).hexdigest()[:12]


@dataclass
class RunResult:
    wf: str
    status: str
    step: str
    state: dict
    reason: str = ""
    seq: int = 0


class Engine:
    def __init__(
        self,
        journal: Journal,
        clock: Clock,
        tools: object,
        pins: PinManifest,
        secret: str,
        budget: Budget | None = None,
        faults: FaultSpec | None = None,
        livelock_limit: int = 6,
    ) -> None:
        self.journal = journal
        self.clock = clock
        self.tools = tools
        self.pins = pins
        self.secret = secret
        self.budget = budget or Budget(max_steps=40, max_children=4)
        self.faults = faults or FaultSpec()
        self.watch = LivelockWatch(limit=livelock_limit)

    def run(self, wf: str, kind: str, params: dict, deadline: int | None = None, max_ticks: int | None = None) -> RunResult:
        rec = self.journal.latest_checkpoint(wf)
        if rec is None:
            state = dict(kind=kind, params=params, deadline=deadline, status="running",
                         effects=[], cancelled=False, compensated=False)
            step = "start"
            seq = self._commit(wf, step, state, typ="start")
        else:
            state = rec["state"]
            step = rec["step"]
            seq = rec["seq"]
            if state.get("status") in {"completed", "failed", "cancelled", "deadlocked", "livelocked"}:
                return RunResult(wf, state["status"], step, state, state.get("reason", "already finished"), rec["seq"])
            if state.get("clock_t") is not None:
                self.clock.t = max(self.clock.t, int(state["clock_t"]))
            self.budget.used_steps = max(self.budget.used_steps, int(state.get("used_steps", 0)))
            self.budget.used_children = max(self.budget.used_children, int(state.get("used_children", 0)))
        ticks = 0
        try:
            while step not in {"completed", "failed", "cancelled", "deadlocked", "livelocked"}:
                if max_ticks is not None and ticks >= max_ticks:
                    state["status"] = "running"
                    return RunResult(wf, "running", step, state, "paused", seq)
                ticks += 1
                self._pre_step(wf, step, state)
                step, state = self._dispatch(wf, step, state)
                seq = self._commit(wf, step, state, typ="step")
                self._after_commit(seq)
        except (CrashFault, KillRequested, PartitionFault, InterruptFault):
            raise
        except (DeadlineExceeded, Cancelled, PinMismatch, ApprovalDenied, BudgetExceeded,
                DeadlockDetected, LivelockDetected) as e:
            status = {
                DeadlineExceeded: "cancelled",
                Cancelled: "cancelled",
                DeadlockDetected: "deadlocked",
                LivelockDetected: "livelocked",
            }.get(type(e), "failed")
            state["status"] = status
            state["reason"] = f"{type(e).__name__}: {e}"
            if status == "cancelled":
                self._compensate(wf, state, reason=str(e))
                step = "cancelled"
            elif type(e) is DeadlockDetected:
                step = "deadlocked"
            elif type(e) is LivelockDetected:
                step = "livelocked"
            else:
                step = "failed"
            seq = self._commit(wf, step, state, typ="terminal")
            return RunResult(wf, state["status"], step, state, state["reason"], seq)
        return RunResult(wf, state.get("status", step), step, state, state.get("reason", ""), self.journal.latest_checkpoint(wf)["seq"])

    def _pre_step(self, wf, step, state) -> None:
        if self.faults.cancel_at_step == step or state.get("cancel_requested"):
            raise Cancelled(f"cancelled at {step}")
        if self.faults.jump_clock_at_step == step and self.faults.jump_clock_to is not None:
            self.clock.t = self.faults.jump_clock_to
        deadline = state.get("deadline")
        if deadline is not None and self.clock.now() > deadline:
            raise DeadlineExceeded(f"deadline {deadline} exceeded at {step}")
        cycle = self.journal.cycle()
        if cycle:
            raise DeadlockDetected(" -> ".join(cycle))
        committed = sum(1 for e in state.get("effects", []) if e.get("status") == "applied")
        self.watch.observe(state_hash(state), committed)
        self.budget.charge_step()
        state["used_steps"] = self.budget.used_steps
        state["used_children"] = self.budget.used_children
        state["clock_t"] = self.clock.now()

    def _commit(self, wf, step, state, typ: str) -> int:
        self.journal.begin()
        try:
            seq = self.journal.append(wf, typ, {"step": step, "status": state.get("status"), "hash": state_hash(state)}, self.clock.now())
            self.journal.checkpoint(wf, step, state, seq, self.clock.now())
            self.journal.commit()
            return seq
        except Exception:
            self.journal.rollback()
            raise

    def _after_commit(self, seq: int) -> None:
        if self.faults.crash_after_seq is not None and seq >= self.faults.crash_after_seq:
            raise CrashFault(f"crash after seq {seq}")
        if self.faults.kill9_after_seq is not None and seq >= self.faults.kill9_after_seq:
            raise KillRequested(f"kill -9 after seq {seq}")

    def _dispatch(self, wf, step, state):
        kind = state["kind"]
        if kind == "payout":
            return self._payout_step(wf, step, state)
        if kind == "deadlock":
            return self._deadlock_step(wf, step, state)
        if kind == "oscillate":
            return self._oscillate_step(wf, step, state)
        if kind == "child":
            return self._child_step(wf, step, state)
        raise ValueError(kind)

    # ----- payout workflow ------------------------------------------------
    def _payout_step(self, wf, step, state):
        params = state["params"]
        case_id = params["case_id"]
        if step == "start":
            self.pins.require("engine", params.get("engine_version", "de-014"))
            return "lookup", state
        if step == "lookup":
            self.pins.require("lookup_tool", self.tools.versions["lookup_account"])
            acc = self.tools.lookup_account(case_id)
            state["account"] = acc
            return "quote", state
        if step == "quote":
            q = self.tools.quote_payout(case_id)
            state["amount"] = q["amount"]
            return "approve", state
        if step == "approve":
            token: ApprovalToken | None = params.get("approval")
            payload = dict(case_id=case_id, amount=state["amount"])
            if token is None:
                raise ApprovalDenied("approval required for consequential payout")
            token.verify(self.secret, params.get("principal", ""), "post_payout", case_id, payload, self.clock.now())
            state["approved"] = True
            return "post", state
        if step == "post":
            key = f"payout:{case_id}"
            result = self._effect(wf, key, "post_payout", dict(case_id=case_id, amount=state["amount"]))
            state["posted"] = result
            state.setdefault("effects", []).append(dict(key=key, action="post_payout", status="applied", result=result))
            return "notify", state
        if step == "notify":
            key = f"notify:{case_id}"
            result = self._effect(wf, key, "notify_ledger", dict(case_id=case_id, amount=state["amount"]))
            state["notified"] = result
            state.setdefault("effects", []).append(dict(key=key, action="notify_ledger", status="applied", result=result))
            return "close", state
        if step == "close":
            self.tools.close_case(case_id)
            state["closed"] = True
            state["status"] = "completed"
            return "completed", state
        if step == "completed":
            return "completed", state
        raise ValueError(step)

    def _effect(self, wf, intent_key, action, payload):
        # Commit the outbox row first (the engine is already between steps).
        # Apply is idempotent on intent_key.
        self.journal.begin()
        try:
            seq = self.journal.append(wf, "outbox", {"key": intent_key, "action": action}, self.clock.now())
            status = self.journal.outbox_put(intent_key, wf, action, payload, seq)
            self.journal.commit()
        except Exception:
            self.journal.rollback()
            raise
        self._after_commit(seq)
        row = self.journal.outbox_row(intent_key)
        if row and row["status"] == "applied":
            return row["result"]
        if action in self.faults.partition_tools:
            raise PartitionFault(f"partition calling {action}")
        if self.faults.interrupt_tool == action and not self.tools.started(intent_key):
            self.tools.mark_started(intent_key, action, payload)
            raise InterruptFault(f"interrupted {action}")
        result = self.tools.apply(action, payload, intent_key)
        self.journal.begin()
        try:
            self.journal.outbox_finish(intent_key, "applied", result)
            self.journal.commit()
        except Exception:
            self.journal.rollback()
            raise
        return result

    def _compensate(self, wf, state, reason: str) -> None:
        if state.get("compensated"):
            return
        case_id = state.get("params", {}).get("case_id")
        if state.get("posted") and case_id:
            key = f"void:{case_id}"
            try:
                result = self._effect(wf, key, "void_payout", dict(case_id=case_id, reason=reason))
                state.setdefault("effects", []).append(dict(key=key, action="void_payout", status="applied", result=result))
                state["compensated"] = True
            except (CrashFault, KillRequested):
                raise
            except Exception as e:
                state["compensate_error"] = f"{type(e).__name__}: {e}"
        else:
            state["compensated"] = True  # nothing to undo

    # ----- deadlock / livelock / child ------------------------------------
    def _deadlock_step(self, wf, step, state):
        first, second = state["params"]["locks"]
        if step == "start":
            return "lock1", state
        if step == "lock1":
            if self.journal.lock_acquire(first, wf, self.clock.now()):
                state["held"] = [first]
                return "lock2", state
            self.journal.lock_wait(first, wf, self.clock.now())
            return "lock1", state  # retry
        if step == "lock2":
            if self.journal.lock_acquire(second, wf, self.clock.now()):
                state["held"] = [first, second]
                state["status"] = "completed"
                return "completed", state
            self.journal.lock_wait(second, wf, self.clock.now())
            return "lock2", state
        raise ValueError(step)

    def _oscillate_step(self, wf, step, state):
        if step == "start":
            state["flag"] = 0
            return "flip", state
        if step == "flip":
            state["flag"] = 1 - int(state.get("flag", 0))
            return "flip", state
        raise ValueError(step)

    def _child_step(self, wf, step, state):
        if step == "start":
            self.budget.charge_child()
            return "work", state
        if step == "work":
            n = int(state["params"].get("work_steps", 1))
            state["worked"] = int(state.get("worked", 0)) + 1
            if state["worked"] >= n:
                state["status"] = "completed"
                return "completed", state
            return "work", state
        raise ValueError(step)


def replay(journal: Journal, wf: str) -> list[dict]:
    """Deterministic reconstruction of applied effects from the journal and outbox."""
    effects = []
    for ev in journal.events(wf):
        if ev["typ"] == "outbox":
            row = journal.outbox_row(ev["payload"]["key"])
            if row:
                effects.append(dict(key=row["intent_key"], action=row["action"], status=row["status"], result=row["result"]))
    return effects


def replay_diff(recorded: list[dict], reconstructed: list[dict]) -> list[str]:
    diffs = []
    if len(recorded) != len(reconstructed):
        diffs.append(f"length {len(recorded)} != {len(reconstructed)}")
    for i, (a, b) in enumerate(zip(recorded, reconstructed)):
        if a != b:
            diffs.append(f"item {i}: {a} != {b}")
    extra = reconstructed[len(recorded):]
    missing = recorded[len(reconstructed):]
    for x in missing:
        diffs.append(f"missing {x}")
    for x in extra:
        diffs.append(f"extra {x}")
    return diffs
