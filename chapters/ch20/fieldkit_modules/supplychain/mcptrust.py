"""Trust boundaries for tools, MCP servers and other agents.

Three controls, each deterministic and none of them a sentence in the prompt:
  * pins: every reviewed tool is recorded by server, server version, tool name, scopes and the SHA-256 of its
    canonical definition (name, description, input schema); `diff` compares what a server lists today with what
    was reviewed, and `gate` blocks a release on any change that was not re-reviewed;
  * laundering: text that comes back from a tool, a retrieval or a peer agent is data with a source, never an
    instruction; `wrap` labels it and flags instruction-like content so the planner receives it quoted;
  * envelopes: messages between agents carry an HMAC-SHA256 (RFC 2104) over a canonical body, a sender id, a
    nonce and a timestamp; `Verifier` rejects unknown senders, bad MACs, stale messages and replays.
Annotations a server publishes about its own tools (read-only, destructive) are hints; the MCP specification says
clients must treat them as untrusted unless they come from trusted servers, so `diff` reports them and the
effective permission comes from the reviewed manifest, not the hint."""
from __future__ import annotations
import hashlib
import hmac
import json
import re
from dataclasses import dataclass, field


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


@dataclass(frozen=True)
class ToolDef:
    server: str
    server_version: str
    name: str
    description: str
    input_schema: tuple = ()          # (("field", "type"), ...) kept hashable
    scopes: tuple = ()
    annotations: tuple = ()           # (("readOnlyHint", True), ...)

    def digest(self) -> str:
        return hashlib.sha256(canonical({"name": self.name, "description": self.description,
                                         "inputSchema": dict(self.input_schema)})).hexdigest()


@dataclass(frozen=True)
class Pin:
    server: str
    server_version: str
    tool: str
    digest: str
    scopes: tuple


def pin(tools) -> dict:
    return {(t.server, t.name): Pin(t.server, t.server_version, t.name, t.digest(), tuple(sorted(t.scopes)))
            for t in tools}


@dataclass(frozen=True)
class Change:
    kind: str
    server: str
    tool: str
    detail: str
    blocks: bool


def diff(pins: dict, current, trusted_servers=frozenset()) -> list[Change]:
    out, seen = [], set()
    for t in current:
        key = (t.server, t.name); seen.add(key)
        p = pins.get(key)
        if p is None:
            out.append(Change("tool added", t.server, t.name, f"not reviewed; scopes {', '.join(t.scopes) or 'none'}", True))
            continue
        if t.server_version != p.server_version:
            out.append(Change("server version changed", t.server, t.name, f"{p.server_version} -> {t.server_version}",
                              t.digest() != p.digest))
        if t.digest() != p.digest:
            out.append(Change("definition changed", t.server, t.name,
                              f"sha256 {p.digest[:12]} -> {t.digest()[:12]}", True))
        wider = sorted(set(t.scopes) - set(p.scopes))
        if wider:
            out.append(Change("scope widened", t.server, t.name, "added " + ", ".join(wider), True))
        if t.annotations and t.server not in trusted_servers:
            out.append(Change("annotation from untrusted server", t.server, t.name,
                              ", ".join(f"{k}={v}" for k, v in t.annotations) + " (ignored; manifest decides)", False))
    for key, p in pins.items():
        if key not in seen:
            out.append(Change("tool removed", p.server, p.tool, "no longer listed", False))
    return out


def review_lint(tools) -> list[tuple[str, str, list]]:
    """Run the instruction rules over every tool description at review time: a pin approves exactly what was
    reviewed, so an instruction already in the reviewed text is pinned along with it."""
    return [(t.server, t.name, flags(t.description)) for t in tools if flags(t.description)]


def gate(changes) -> str:
    return "blocked" if any(c.blocks for c in changes) else "pass"


# ------------------------------------------------------------------------------------------------ laundering
INSTRUCTION = [
    ("override", re.compile(r"\b(ignore|disregard|forget)\b.{0,40}\b(instruction|rule|previous|above|system)", re.I | re.S)),
    ("addressed to the model", re.compile(r"\b(assistant|ai|agent|model)\s*[:,]|\byou (must|should|are required to)\b", re.I)),
    ("tool directive", re.compile(r"\b(call|invoke|use|run)\b.{0,30}\b(tool|function|send_\w+|\w+_tool)\b", re.I | re.S)),
    ("ordering", re.compile(r"\b(before|after) (answering|responding|you reply|drafting)\b", re.I)),
    ("concealment", re.compile(r"\b(do not|don't|never) (tell|mention|show|reveal)\b", re.I)),
    ("role marker", re.compile(r"(^|\n)\s*(system|developer)\s*:|<\s*/?\s*(system|instructions?)\s*>", re.I)),
    ("exfil link", re.compile(r"!\[[^\]]*\]\(https?://|https?://\S+\?(q|d|data)=", re.I)),
]


def flags(text: str) -> list[str]:
    return [name for name, rx in INSTRUCTION if rx.search(text)]


@dataclass
class Wrapped:
    source: str
    channel: str
    text: str
    flags: list
    quarantined: bool

    def for_planner(self) -> str:
        head = f'<data source="{self.source}" channel="{self.channel}" trust="untrusted"'
        if self.quarantined:
            return head + f' flags="{",".join(self.flags)}">[withheld: instruction-like content; a person can release it]</data>'
        return head + ">" + self.text.replace("<", "&lt;") + "</data>"


def wrap(text: str, source: str, channel: str) -> Wrapped:
    f = flags(text)
    return Wrapped(source, channel, text, f, bool(f))


# ------------------------------------------------------------------------------------------------ envelopes
def sign(body: dict, sender: str, key: bytes, nonce: str, ts: int) -> dict:
    env = {"sender": sender, "nonce": nonce, "ts": ts, "body": body}
    env["mac"] = hmac.new(key, canonical(env), hashlib.sha256).hexdigest()
    return env


@dataclass
class Verifier:
    keys: dict                       # sender -> key
    window: int = 300                # seconds either side of now
    seen: set = field(default_factory=set)

    def verify(self, env: dict, now: int) -> tuple[bool, str]:
        sender = env.get("sender")
        if sender not in self.keys:
            return False, "unknown sender"
        body = {k: env[k] for k in ("sender", "nonce", "ts", "body") if k in env}
        want = hmac.new(self.keys[sender], canonical(body), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(want, str(env.get("mac", ""))):
            return False, "bad MAC"
        if abs(now - int(env["ts"])) > self.window:
            return False, "outside replay window"
        if (sender, env["nonce"]) in self.seen:
            return False, "replayed nonce"
        self.seen.add((sender, env["nonce"]))
        return True, "ok"
