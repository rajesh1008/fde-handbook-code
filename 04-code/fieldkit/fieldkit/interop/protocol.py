"""Shared protocol constants and message helpers for the DE-013 interop lab.

This is a labeled stand-in. It follows the official message shapes, version
headers, error codes and task states checked on 2 December 2026 (IST) against:

- MCP specification revision 2026-07-28 (schema.ts LATEST_PROTOCOL_VERSION;
  GitHub release published 2026-07-28T16:47:49Z).
- A2A specification 1.0.1 (changelog date 2026-05-26; GitHub release
  published 2026-05-28T11:34:36Z). Protocol negotiation uses Major.Minor
  ``A2A-Version: 1.0``; patch numbers are not used in version negotiation.

It is not a complete conformance suite of every MUST in either specification.
"""

from __future__ import annotations

import re
from typing import Any

# Official MCP revision, checked 2 December 2026.
MCP_PROTOCOL_VERSION = "2026-07-28"
MCP_HEADER_VERSION = "MCP-Protocol-Version"
MCP_HEADER_METHOD = "Mcp-Method"
MCP_HEADER_NAME = "Mcp-Name"
MCP_META_VERSION = "io.modelcontextprotocol/protocolVersion"
MCP_META_CLIENT = "io.modelcontextprotocol/clientInfo"
MCP_META_CAPS = "io.modelcontextprotocol/clientCapabilities"
MCP_META_SERVER = "io.modelcontextprotocol/serverInfo"
# Official MCP error codes from schema.ts (2026-07-28).
MCP_HEADER_MISMATCH = -32020
MCP_UNSUPPORTED_PROTOCOL_VERSION = -32022

# Official A2A protocol version for negotiation (Major.Minor). The latest
# specification *text* is 1.0.1; clients send 1.0, not the patch number.
A2A_PROTOCOL_VERSION = "1.0"
A2A_SPEC_RELEASE = "1.0.1"
A2A_HEADER_VERSION = "A2A-Version"
A2A_CONTENT_TYPE = "application/a2a+json"
# Official JSON-RPC code for VersionNotSupportedError (A2A §5.4).
A2A_VERSION_NOT_SUPPORTED = -32009
A2A_UNSUPPORTED_OPERATION = -32004
A2A_TASK_NOT_FOUND = -32001

# Official TaskState enum values from specification/a2a.proto at v1.0.1.
TASK_STATE_UNSPECIFIED = "TASK_STATE_UNSPECIFIED"
TASK_STATE_SUBMITTED = "TASK_STATE_SUBMITTED"
TASK_STATE_WORKING = "TASK_STATE_WORKING"
TASK_STATE_COMPLETED = "TASK_STATE_COMPLETED"
TASK_STATE_FAILED = "TASK_STATE_FAILED"
TASK_STATE_CANCELED = "TASK_STATE_CANCELED"
TASK_STATE_INPUT_REQUIRED = "TASK_STATE_INPUT_REQUIRED"
TASK_STATE_REJECTED = "TASK_STATE_REJECTED"
TASK_STATE_AUTH_REQUIRED = "TASK_STATE_AUTH_REQUIRED"
TERMINAL_STATES = frozenset({
    TASK_STATE_COMPLETED, TASK_STATE_FAILED,
    TASK_STATE_CANCELED, TASK_STATE_REJECTED,
})

# Decision classes the gateway must keep distinct.
PROTOCOL = "protocol"
SECURITY = "security"
OK = "ok"

TRACEPARENT_RE = re.compile(
    r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$"
)


def jsonrpc_request(method: str, params: dict | None, req_id: int | str) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params or {}}


def jsonrpc_result(req_id: int | str, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def jsonrpc_error(req_id: int | str | None, code: int, message: str, data: Any = None) -> dict:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


def parse_traceparent(value: str | None) -> tuple[str, str, str] | None:
    if not value:
        return None
    m = TRACEPARENT_RE.match(value.strip())
    if not m:
        return None
    return m.group(1), m.group(2), m.group(3)


def make_traceparent(trace_id: str, span_id: str, flags: str = "01") -> str:
    return f"00-{trace_id}-{span_id}-{flags}"


def child_span(parent: str, span_id: str) -> str:
    parsed = parse_traceparent(parent)
    if not parsed:
        raise ValueError("parent traceparent is not a valid W3C traceparent")
    tid, _sid, flags = parsed
    return make_traceparent(tid, span_id, flags)
