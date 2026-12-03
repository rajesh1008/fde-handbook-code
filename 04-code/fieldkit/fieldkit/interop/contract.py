"""Frozen interoperability contract between independently written agents.

The suite agent and the claims side are checked against this document
separately. A change to a tool name, a required argument, a skill id, or a
negotiated protocol version fails the contract even if a server still answers.
"""

from __future__ import annotations

from typing import Any

from .protocol import (
    A2A_PROTOCOL_VERSION, A2A_SPEC_RELEASE, MCP_PROTOCOL_VERSION,
    TASK_STATE_SUBMITTED, TASK_STATE_WORKING, TASK_STATE_COMPLETED,
    TASK_STATE_FAILED, TASK_STATE_CANCELED, TASK_STATE_REJECTED,
    TASK_STATE_INPUT_REQUIRED, TASK_STATE_AUTH_REQUIRED,
)

CONTRACT: dict[str, Any] = {
    "name": "northline-interop-v1",
    "seed": 13,
    "label": "labeled synthetic stand-in; not an engagement record",
    "mcp": {
        "protocol_version": MCP_PROTOCOL_VERSION,
        "server_name": "northline-claims-core",
        "tools": {
            "lookup_claim": {
                "required": ["claim_id"],
                "properties": {"claim_id": "string"},
                "scope": "claims.read",
                "side_effect": False,
            },
            "reserve_payment": {
                "required": ["claim_id", "amount"],
                "properties": {"claim_id": "string", "amount": "integer"},
                "scope": "claims.pay",
                "side_effect": True,
            },
            "list_siu_flags": {
                "required": ["claim_id"],
                "properties": {"claim_id": "string"},
                "scope": "siu.read",
                "side_effect": False,
            },
        },
    },
    "a2a": {
        "protocol_version": A2A_PROTOCOL_VERSION,
        "spec_release": A2A_SPEC_RELEASE,
        "skill_id": "summarize-or-reserve-claim",
        "agent_name": "Northline Claims Brain",
        "task_states": [
            TASK_STATE_SUBMITTED, TASK_STATE_WORKING, TASK_STATE_COMPLETED,
            TASK_STATE_FAILED, TASK_STATE_CANCELED, TASK_STATE_REJECTED,
            TASK_STATE_INPUT_REQUIRED, TASK_STATE_AUTH_REQUIRED,
        ],
        "send_method": "SendMessage",
        "get_method": "GetTask",
        "cancel_method": "CancelTask",
    },
}


def tool_schema_errors(listed_tools: list[dict], contract: dict | None = None) -> list[str]:
    """Return contract violations in a tools/list payload. Empty means a match."""
    c = (contract or CONTRACT)["mcp"]
    have = {t["name"]: t for t in listed_tools}
    errors = []
    for name, spec in c["tools"].items():
        if name not in have:
            errors.append(f"missing tool {name}")
            continue
        schema = have[name].get("inputSchema") or have[name].get("input_schema") or {}
        required = set(schema.get("required") or [])
        expect = set(spec["required"])
        if not expect.issubset(required):
            errors.append(f"{name}: required args {sorted(expect - required)} missing from schema")
        props = schema.get("properties") or {}
        for pname in spec["properties"]:
            if pname not in props:
                errors.append(f"{name}: property {pname} missing")
    return errors


def agent_card_errors(card: dict, contract: dict | None = None) -> list[str]:
    c = (contract or CONTRACT)["a2a"]
    errors = []
    if card.get("name") != c["agent_name"]:
        errors.append(f"agent name {card.get('name')!r} != {c['agent_name']!r}")
    skills = card.get("skills") or []
    ids = {s.get("id") for s in skills}
    if c["skill_id"] not in ids:
        errors.append(f"missing skill {c['skill_id']}")
    version = card.get("protocolVersion") or card.get("protocol_version")
    if version and version != c["protocol_version"]:
        errors.append(f"card protocolVersion {version!r} != {c['protocol_version']!r}")
    return errors
