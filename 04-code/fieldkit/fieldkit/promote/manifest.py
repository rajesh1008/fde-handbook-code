"""Release units for a model-and-agent system: a content-addressed bundle manifest, a pin lint,
a component diff, and the stages a change must pass, chosen from what changed.

A bundle is every artifact that can change the system's behavior: code, model snapshot, prompt,
tool schemas, guardrail rule cards, retrieval index snapshot, router thresholds, evaluation set and
journal schema. Its digest changes when any of them changes, so "what is in production" has one answer.
"""
from __future__ import annotations
import hashlib
import json
import re
from dataclasses import dataclass, field

KINDS = ("code", "model", "prompt", "tools", "guardrails", "retrieval", "router", "eval_set", "journal_schema")

# Stages in pipeline order. "rebaseline" re-scores the incumbent on a changed evaluation set.
STAGE_ORDER = ("build", "offline", "redteam", "shadow", "rollback_drill", "canary", "rebaseline")

REQUIRED = {
    "code": ("build", "offline", "canary"),
    "model": ("build", "offline", "redteam", "shadow", "canary"),
    "prompt": ("build", "offline", "redteam", "shadow", "canary"),
    "tools": ("build", "offline", "shadow", "canary"),
    "guardrails": ("build", "offline", "redteam", "canary"),
    "retrieval": ("build", "offline", "shadow", "canary"),
    "router": ("build", "offline", "shadow", "canary"),
    "eval_set": ("build", "rebaseline"),
    "journal_schema": ("build", "offline", "rollback_drill", "canary"),
}
# An unknown kind fails toward testing: every behavior stage runs.
UNKNOWN_STAGES = ("build", "offline", "redteam", "shadow", "rollback_drill", "canary")

# A model reference must name a dated snapshot. Aliases move underneath you.
PIN = re.compile(r"^[a-z0-9_.\-]+/[a-z0-9_.\-]+-\d{4}-\d{2}-\d{2}$")
ALIASES = ("latest", "stable", "default", "current", "preview")


@dataclass(frozen=True)
class Bundle:
    name: str
    components: dict = field(default_factory=dict)

    def digest(self) -> str:
        body = json.dumps(self.components, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(body.encode()).hexdigest()

    def short(self) -> str:
        return self.digest()[:12]


def lint(bundle: Bundle) -> list[str]:
    """Refuse a bundle that cannot be reproduced: a missing component, or a model alias instead of a pin."""
    out = []
    for k in ("code", "model", "prompt", "tools", "guardrails", "router", "eval_set"):
        if not bundle.components.get(k):
            out.append(f"{bundle.name}: missing component '{k}'")
    m = str(bundle.components.get("model", ""))
    if m:
        tail = m.split("/")[-1]
        if any(tail.endswith("-" + a) or tail == a for a in ALIASES):
            out.append(f"{bundle.name}: model '{m}' is an alias, not a pinned snapshot")
        elif not PIN.match(m):
            out.append(f"{bundle.name}: model '{m}' does not name a dated snapshot")
    return out


def diff(old: Bundle, new: Bundle) -> list[str]:
    keys = sorted(set(old.components) | set(new.components))
    return [k for k in keys if old.components.get(k) != new.components.get(k)]


def required_stages(changed: list[str]) -> list[str]:
    need = set()
    for k in changed:
        need.update(REQUIRED.get(k, UNKNOWN_STAGES))
    if not changed:
        need.add("build")
    return [s for s in STAGE_ORDER if s in need]
