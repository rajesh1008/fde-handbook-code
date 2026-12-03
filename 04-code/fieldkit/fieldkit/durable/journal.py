"""SQLite WAL journal for durable agent workflows (DE-014).

The journal is the source of truth. Checkpoints and outbox rows are committed
in the same transaction as the event that produced them, so a kill -9 cannot
leave a half-applied side effect without a matching log record. Labeled
synthetic labs use this module; it is not a production claims-core.
"""
from __future__ import annotations

import json
import sqlite3
from typing import Any


def _enc_default(o):
    from fieldkit.durable.govern import ApprovalToken
    if isinstance(o, ApprovalToken):
        return {
            "__token__": True,
            "principal": o.principal,
            "action": o.action,
            "resource": o.resource,
            "payload_digest": o.payload_digest,
            "expires": o.expires,
            "signature": o.signature,
        }
    raise TypeError(f"not jsonable: {type(o)}")


def dumps(obj) -> str:
    return json.dumps(obj, sort_keys=True, default=_enc_default)


def _revive(obj):
    if isinstance(obj, dict) and obj.get("__token__") is True:
        from fieldkit.durable.govern import ApprovalToken
        return ApprovalToken(
            principal=obj["principal"], action=obj["action"], resource=obj["resource"],
            payload_digest=obj["payload_digest"], expires=obj["expires"], signature=obj["signature"],
        )
    return obj


def loads(s: str):
    return json.loads(s, object_hook=_revive)

SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=FULL;
CREATE TABLE IF NOT EXISTS events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    wf TEXT NOT NULL,
    typ TEXT NOT NULL,
    payload TEXT NOT NULL,
    t INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS checkpoints (
    wf TEXT PRIMARY KEY,
    step TEXT NOT NULL,
    state TEXT NOT NULL,
    seq INTEGER NOT NULL,
    t INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS outbox (
    intent_key TEXT PRIMARY KEY,
    wf TEXT NOT NULL,
    action TEXT NOT NULL,
    payload TEXT NOT NULL,
    status TEXT NOT NULL,
    result TEXT,
    seq INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS locks (
    resource TEXT PRIMARY KEY,
    wf TEXT NOT NULL,
    waiting_for TEXT,
    t INTEGER NOT NULL
);
"""


class Journal:
    def __init__(self, path: str) -> None:
        self.path = path
        self.cx = sqlite3.connect(path, isolation_level=None)
        self.cx.execute("PRAGMA journal_mode=WAL")
        self.cx.execute("PRAGMA synchronous=FULL")
        self.cx.executescript(SCHEMA)

    def close(self) -> None:
        self.cx.close()

    def begin(self) -> None:
        self.cx.execute("BEGIN IMMEDIATE")

    def commit(self) -> None:
        self.cx.execute("COMMIT")

    def rollback(self) -> None:
        try:
            self.cx.execute("ROLLBACK")
        except sqlite3.OperationalError:
            pass

    def append(self, wf: str, typ: str, payload: dict, t: int) -> int:
        cur = self.cx.execute(
            "INSERT INTO events(wf, typ, payload, t) VALUES (?,?,?,?)",
            (wf, typ, dumps(payload), t),
        )
        return int(cur.lastrowid)

    def checkpoint(self, wf: str, step: str, state: dict, seq: int, t: int) -> None:
        self.cx.execute(
            "INSERT INTO checkpoints(wf, step, state, seq, t) VALUES (?,?,?,?,?) "
            "ON CONFLICT(wf) DO UPDATE SET step=excluded.step, state=excluded.state, "
            "seq=excluded.seq, t=excluded.t",
            (wf, step, dumps(state), seq, t),
        )

    def events(self, wf: str | None = None) -> list[dict]:
        q = "SELECT seq, wf, typ, payload, t FROM events"
        args: tuple = ()
        if wf is not None:
            q += " WHERE wf=?"; args = (wf,)
        q += " ORDER BY seq"
        rows = []
        for seq, w, typ, payload, t in self.cx.execute(q, args):
            rows.append(dict(seq=seq, wf=w, typ=typ, payload=loads(payload), t=t))
        return rows

    def latest_checkpoint(self, wf: str) -> dict | None:
        row = self.cx.execute(
            "SELECT step, state, seq, t FROM checkpoints WHERE wf=?", (wf,)
        ).fetchone()
        if not row:
            return None
        step, state, seq, t = row
        return dict(step=step, state=loads(state), seq=seq, t=t)

    def outbox_put(self, intent_key: str, wf: str, action: str, payload: dict, seq: int) -> str:
        row = self.cx.execute("SELECT status FROM outbox WHERE intent_key=?", (intent_key,)).fetchone()
        if row:
            return row[0]
        self.cx.execute(
            "INSERT INTO outbox(intent_key, wf, action, payload, status, result, seq) "
            "VALUES (?,?,?,?,?,?,?)",
            (intent_key, wf, action, dumps(payload), "pending", None, seq),
        )
        return "pending"

    def outbox_finish(self, intent_key: str, status: str, result: Any) -> None:
        self.cx.execute(
            "UPDATE outbox SET status=?, result=? WHERE intent_key=?",
            (status, dumps(result), intent_key),
        )

    def outbox_row(self, intent_key: str) -> dict | None:
        row = self.cx.execute(
            "SELECT intent_key, wf, action, payload, status, result, seq FROM outbox WHERE intent_key=?",
            (intent_key,),
        ).fetchone()
        if not row:
            return None
        return dict(
            intent_key=row[0], wf=row[1], action=row[2],
            payload=loads(row[3]), status=row[4],
            result=None if row[5] is None else loads(row[5]), seq=row[6],
        )

    def outbox_all(self, wf: str | None = None) -> list[dict]:
        q = "SELECT intent_key FROM outbox"
        args: tuple = ()
        if wf is not None:
            q += " WHERE wf=?"; args = (wf,)
        return [self.outbox_row(k[0]) for k in self.cx.execute(q, args)]

    def lock_acquire(self, resource: str, wf: str, t: int) -> bool:
        row = self.cx.execute("SELECT wf FROM locks WHERE resource=?", (resource,)).fetchone()
        if row is None:
            self.cx.execute("INSERT INTO locks(resource, wf, waiting_for, t) VALUES (?,?,NULL,?)", (resource, wf, t))
            return True
        return row[0] == wf

    def lock_wait(self, resource: str, wf: str, t: int) -> None:
        self.cx.execute(
            "INSERT INTO locks(resource, wf, waiting_for, t) VALUES (?,?,?,?) "
            "ON CONFLICT(resource) DO UPDATE SET waiting_for=excluded.waiting_for, t=excluded.t "
            "WHERE locks.wf=excluded.wf",
            (f"wait:{wf}:{resource}", wf, resource, t),
        )
        # record wait-for without stealing the lock
        self.cx.execute(
            "INSERT INTO locks(resource, wf, waiting_for, t) VALUES (?,?,?,?) "
            "ON CONFLICT(resource) DO UPDATE SET waiting_for=excluded.waiting_for, t=excluded.t",
            (f"wait:{wf}", wf, resource, t),
        )

    def lock_release(self, resource: str, wf: str) -> None:
        self.cx.execute("DELETE FROM locks WHERE resource=? AND wf=?", (resource, wf))
        self.cx.execute("DELETE FROM locks WHERE wf=? AND resource LIKE 'wait:%'", (wf,))

    def wait_for_graph(self) -> dict[str, str]:
        # wf -> resource it waits for, and resource -> holder
        waits = {}
        holders = {}
        for resource, wf, waiting_for, _t in self.cx.execute("SELECT resource, wf, waiting_for, t FROM locks"):
            if waiting_for:
                waits[wf] = waiting_for
            elif not resource.startswith("wait:"):
                holders[resource] = wf
        # edge: waiter -> holder of the resource it wants
        return {wf: holders[res] for wf, res in waits.items() if res in holders}

    def cycle(self) -> list[str] | None:
        graph = self.wait_for_graph()
        seen: set[str] = set()
        for start in graph:
            path = []
            cur = start
            while cur in graph and cur not in path and cur not in seen:
                path.append(cur)
                cur = graph[cur]
            if cur in path:
                return path[path.index(cur):] + [cur]
            seen.update(path)
        return None
