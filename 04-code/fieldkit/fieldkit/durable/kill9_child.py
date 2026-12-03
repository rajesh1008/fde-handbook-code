"""Child process for the kill -9 durability test. Not imported by production code."""
from __future__ import annotations

import os
import signal
import sys

from fieldkit.durable.desk import Desk
from fieldkit.durable.engine import Clock, Engine
from fieldkit.durable.faults import KillRequested
from fieldkit.durable.govern import ApprovalToken, PinManifest
from fieldkit.durable.journal import Journal

SECRET = "meridian-seed-14"
PINS = PinManifest({"engine": "de-014", "lookup_tool": "1.2.0"})


def main(argv: list[str]) -> int:
    db, wf, after = argv[1], argv[2], int(argv[3])
    clock = Clock(0)
    token = ApprovalToken.issue(SECRET, "adjuster", "post_payout", "MD-1407",
                                {"case_id": "MD-1407", "amount": 1800}, expires=10_000)
    eng = Engine(
        Journal(db), clock, Desk(), PINS, SECRET,
        faults=__import__("fieldkit.durable.faults", fromlist=["FaultSpec"]).FaultSpec(kill9_after_seq=after),
    )
    try:
        eng.run(wf, "payout", dict(case_id="MD-1407", engine_version="de-014",
                                   principal="adjuster", approval=token))
    except KillRequested:
        os.kill(os.getpid(), signal.SIGKILL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
