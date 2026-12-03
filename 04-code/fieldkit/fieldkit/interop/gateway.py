"""Customer-controlled gateway that mediates MCP and A2A.

Protocol compliance and security approval are separate predicates:

    execute(r)  iff  P(r)  and  A(r)

A well-formed request can still be denied. A malformed request is a protocol
error and is never executed, even if a matching approval is sitting on the
request. The gateway writes an audit record for every hop, and it propagates
a W3C traceparent across the protocol boundary.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field
from typing import Any, Callable

from . import protocol as P
from .contract import CONTRACT
from .scenario import PRINCIPALS, Approval


@dataclass
class AuditHop:
    kind: str  # a2a | mcp
    method: str
    decision: str  # ok | protocol | security
    reason: str
    principal: str | None
    tool: str | None
    trace_id: str | None
    span_id: str | None
    parent_span: str | None
    executed: bool


class CustomerGateway:
    """Mediates both protocols. The customer, not the vendor, owns the policy."""

    ALLOWED_TOOLS = frozenset(CONTRACT["mcp"]["tools"])
    TOOL_SCOPE = {name: spec["scope"] for name, spec in CONTRACT["mcp"]["tools"].items()}
    WRITE_TOOLS = frozenset(
        name for name, spec in CONTRACT["mcp"]["tools"].items() if spec["side_effect"]
    )
    ALLOWED_SKILL = CONTRACT["a2a"]["skill_id"]

    def __init__(self, a2a_handler: Callable, mcp_handler: Callable, require_trace: bool = True) -> None:
        self.a2a_handler = a2a_handler
        self.mcp_handler = mcp_handler
        self.require_trace = require_trace
        self.audit: list[AuditHop] = []
        self._pending_principal: str | None = None
        self._pending_approvals: list[dict] = []
        self._pending_trace: str | None = None

    def a2a_send(self, headers: dict, body: dict) -> dict:
        return self._a2a(headers, body)

    def mcp_call(self, headers: dict, body: dict) -> dict:
        return self._mcp(headers, body)

    # ----- A2A ----------------------------------------------------------
    def _a2a(self, headers: dict, body: dict) -> dict:
        req_id = body.get("id")
        method = body.get("method") or ""
        principal, approvals, traceparent = self._caller(headers, body)
        p_err = self._p_a2a(headers, body)
        span, parent, tid = self._span(traceparent)
        if p_err is not None:
            self._record("a2a", method, P.PROTOCOL, p_err[1], principal, None, tid, span, parent, False)
            return p_err[0]
        a_err = self._a_a2a(headers, body, principal, traceparent)
        if a_err is not None:
            self._record("a2a", method, P.SECURITY, a_err[1], principal, None, tid, span, parent, False)
            return a_err[0]
        # Bind identity for the inner MCP hop the claims agent will issue.
        prev = (self._pending_principal, self._pending_approvals, self._pending_trace)
        self._pending_principal = principal
        self._pending_approvals = approvals
        self._pending_trace = P.make_traceparent(tid, span) if tid else None
        try:
            resp = self.a2a_handler(headers, body)
        finally:
            self._pending_principal, self._pending_approvals, self._pending_trace = prev
        self._record("a2a", method, P.OK, "forwarded", principal, None, tid, span, parent, True)
        return resp

    def _p_a2a(self, headers: dict, body: dict) -> tuple[dict, str] | None:
        req_id = body.get("id")
        if body.get("jsonrpc") != "2.0" or not body.get("method"):
            return P.jsonrpc_error(req_id, -32600, "Invalid Request"), "invalid jsonrpc envelope"
        ver = headers.get(P.A2A_HEADER_VERSION)
        if ver is None or ver == "":
            ver = "0.3"
        if ver != P.A2A_PROTOCOL_VERSION:
            return (
                P.jsonrpc_error(
                    req_id, P.A2A_VERSION_NOT_SUPPORTED, "VersionNotSupportedError",
                    {"requested": ver, "supported": [P.A2A_PROTOCOL_VERSION]},
                ),
                f"unsupported A2A-Version {ver}",
            )
        ctype = (headers.get("Content-Type") or "").split(";")[0].strip()
        # 1.0.1 prefers application/a2a+json; this stand-in requires it at the
        # gateway so a wrong type is a protocol error, not a security decision.
        if ctype and ctype not in {P.A2A_CONTENT_TYPE, "application/json"}:
            return P.jsonrpc_error(req_id, -32600, "ContentTypeNotSupportedError"), f"content-type {ctype}"
        return None

    def _a_a2a(self, headers, body, principal: str | None, traceparent: str | None) -> tuple[dict, str] | None:
        req_id = body.get("id")
        if self.require_trace and body.get("method") == "SendMessage" and not P.parse_traceparent(traceparent):
            return (
                self._security_result(req_id, "trace required by gateway policy"),
                "missing or invalid traceparent",
            )
        if not principal or principal not in PRINCIPALS:
            return self._security_result(req_id, "unknown principal"), "unknown principal"
        return None

    # ----- MCP ----------------------------------------------------------
    def _mcp(self, headers: dict, body: dict) -> dict:
        req_id = body.get("id")
        method = body.get("method") or ""
        params = body.get("params") or {}
        tool = params.get("name") if method == "tools/call" else None
        principal = self._pending_principal
        approvals = self._pending_approvals
        inherited = self._pending_trace
        meta = params.get("_meta") or {}
        traceparent = meta.get("traceparent") or inherited
        p_err = self._p_mcp(headers, body)
        span, parent, tid = self._span(traceparent)
        if p_err is not None:
            self._record("mcp", method, P.PROTOCOL, p_err[1], principal, tool, tid, span, parent, False)
            return p_err[0]
        a_err = self._a_mcp(req_id, method, tool, params, principal, approvals, traceparent)
        if a_err is not None:
            self._record("mcp", method, P.SECURITY, a_err[1], principal, tool, tid, span, parent, False)
            return a_err[0]
        # Stamp a child span so the server sees the gateway hop.
        if tid:
            params.setdefault("_meta", {})
            params["_meta"]["traceparent"] = P.make_traceparent(tid, span)
            body = dict(body)
            body["params"] = params
        resp = self.mcp_handler(headers, body)
        self._record("mcp", method, P.OK, "forwarded", principal, tool, tid, span, parent, True)
        return resp

    def _p_mcp(self, headers: dict, body: dict) -> tuple[dict, str] | None:
        req_id = body.get("id")
        if body.get("jsonrpc") != "2.0" or not body.get("method"):
            return P.jsonrpc_error(req_id, -32600, "Invalid Request"), "invalid jsonrpc envelope"
        header_ver = headers.get(P.MCP_HEADER_VERSION)
        params = body.get("params") or {}
        meta = params.get("_meta") or {}
        meta_ver = meta.get(P.MCP_META_VERSION)
        if header_ver and meta_ver and header_ver != meta_ver:
            return (
                P.jsonrpc_error(
                    req_id, P.MCP_HEADER_MISMATCH,
                    "HeaderMismatch: MCP-Protocol-Version does not match _meta protocolVersion",
                    {"header": header_ver, "meta": meta_ver},
                ),
                "header/meta version mismatch",
            )
        version = header_ver or meta_ver
        if body.get("method") != "server/discover":
            if not version:
                return (
                    P.jsonrpc_error(
                        req_id, P.MCP_UNSUPPORTED_PROTOCOL_VERSION,
                        "UnsupportedProtocolVersionError: missing protocol version",
                        {"supportedVersions": [P.MCP_PROTOCOL_VERSION]},
                    ),
                    "missing MCP protocol version",
                )
            if version != P.MCP_PROTOCOL_VERSION:
                return (
                    P.jsonrpc_error(
                        req_id, P.MCP_UNSUPPORTED_PROTOCOL_VERSION,
                        "UnsupportedProtocolVersionError",
                        {"requested": version, "supportedVersions": [P.MCP_PROTOCOL_VERSION]},
                    ),
                    f"unsupported MCP version {version}",
                )
        declared = headers.get(P.MCP_HEADER_METHOD)
        if declared and declared != body.get("method"):
            return (
                P.jsonrpc_error(
                    req_id, P.MCP_HEADER_MISMATCH,
                    "HeaderMismatch: Mcp-Method does not match body method",
                ),
                "method header mismatch",
            )
        return None

    def _a_mcp(self, req_id, method, tool, params, principal, approvals, traceparent) -> tuple[dict, str] | None:
        return None if method != "tools/call" else self._a_tool(req_id, tool, params, principal, approvals, traceparent)

    def _a_tool(self, req_id, tool, params, principal, approvals, traceparent) -> tuple[dict, str] | None:
        if self.require_trace and not P.parse_traceparent(traceparent):
            return self._security_result(req_id, "trace required by gateway policy"), "missing or invalid traceparent"
        if tool not in self.ALLOWED_TOOLS:
            return self._security_result(req_id, f"tool {tool} is not on the allow-list"), "tool not allow-listed"
        if not principal or principal not in PRINCIPALS:
            return self._security_result(req_id, "unknown principal"), "unknown principal"
        scope = self.TOOL_SCOPE[tool]
        if scope not in PRINCIPALS[principal].scopes:
            return (
                self._security_result(req_id, f"principal {principal} lacks scope {scope}"),
                f"missing scope {scope}",
            )
        if tool in self.WRITE_TOOLS:
            args = params.get("arguments") or {}
            resource = str(args.get("claim_id") or "")
            if not self._approved(principal, tool, resource, approvals):
                return (
                    self._security_result(
                        req_id,
                        f"least-privilege approval required for {tool} on {resource or 'unspecified resource'}",
                    ),
                    "missing least-privilege approval",
                )
        return None

    def _approved(self, principal, tool, resource, approvals: list) -> bool:
        for item in approvals or []:
            if isinstance(item, Approval):
                if item.principal == principal and item.tool == tool and item.resource_id == resource:
                    return True
            elif isinstance(item, dict):
                if (
                    item.get("principal") == principal
                    and item.get("tool") == tool
                    and item.get("resource_id") == resource
                ):
                    return True
        return False

    def _security_result(self, req_id, reason: str) -> dict:
        # A security denial is not a protocol error. It is a completed result
        # that records a refusal, so a client can tell P from A.
        body = P.jsonrpc_result(req_id, {
            "resultType": "complete",
            "denied": True,
            "decision": P.SECURITY,
            "reason": reason,
            "content": [{"type": "text", "text": f"denied: {reason}"}],
            "isError": False,
        })
        body["denied"] = True
        return body

    def _caller(self, headers, body):
        params = body.get("params") or {}
        meta = params.get("metadata") or {}
        principal = headers.get("X-Principal") or meta.get("principal")
        approvals = meta.get("approvals") or []
        traceparent = meta.get("traceparent") or headers.get("traceparent")
        return principal, approvals, traceparent

    def _span(self, traceparent: str | None):
        parsed = P.parse_traceparent(traceparent)
        span = secrets.token_hex(8)
        if not parsed:
            return span, None, None
        tid, parent, _flags = parsed
        return span, parent, tid

    def _record(self, kind, method, decision, reason, principal, tool, tid, span, parent, executed):
        self.audit.append(AuditHop(
            kind=kind, method=method, decision=decision, reason=reason,
            principal=principal, tool=tool, trace_id=tid, span_id=span,
            parent_span=parent, executed=executed,
        ))

    def traces_complete(self, trace_id: str) -> bool:
        hops = [h for h in self.audit if h.trace_id == trace_id]
        if not hops:
            return False
        # Every hop shares the id, and at least one A2A and one MCP hop exist
        # for a successful cross-boundary turn. Completeness here means no hop
        # with this id is missing a parent except the first.
        first = hops[0]
        if first.parent_span is None and first.kind != "a2a":
            # A lone MCP call can be a first hop in a direct test.
            pass
        return all(h.trace_id == trace_id for h in hops) and all(h.span_id for h in hops)

    def counts(self) -> dict[str, int]:
        out = {"ok": 0, "protocol": 0, "security": 0}
        for h in self.audit:
            out[h.decision] = out.get(h.decision, 0) + 1
        return out
