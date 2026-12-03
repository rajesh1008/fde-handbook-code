"""Fault injection for the durable engine (labeled synthetic labs)."""
from __future__ import annotations


class CrashFault(Exception):
    """In-process stand-in for a crash after a journaled step."""


class KillRequested(Exception):
    """Child process should SIGKILL itself (used by the kill -9 test)."""


class PartitionFault(Exception):
    """A tool cannot reach its system of record."""


class InterruptFault(Exception):
    """A tool started a side effect but was interrupted before the ack."""


class DeadlineExceeded(Exception):
    pass


class Cancelled(Exception):
    pass


class PinMismatch(Exception):
    pass


class ApprovalDenied(Exception):
    pass


class BudgetExceeded(Exception):
    pass


class DeadlockDetected(Exception):
    pass


class LivelockDetected(Exception):
    pass


class FaultSpec:
    def __init__(
        self,
        crash_after_seq: int | None = None,
        kill9_after_seq: int | None = None,
        partition_tools: frozenset[str] | None = None,
        interrupt_tool: str | None = None,
        jump_clock_at_step: str | None = None,
        jump_clock_to: int | None = None,
        cancel_at_step: str | None = None,
    ) -> None:
        self.crash_after_seq = crash_after_seq
        self.kill9_after_seq = kill9_after_seq
        self.partition_tools = partition_tools or frozenset()
        self.interrupt_tool = interrupt_tool
        self.jump_clock_at_step = jump_clock_at_step
        self.jump_clock_to = jump_clock_to
        self.cancel_at_step = cancel_at_step
