"""Stand-in MCP server implementing a 2026-07-28 subset for the lab.

Independently written from the suite agent: this module does not import
suite_agent, claims_agent, or the gateway. Protocol compliance lives here.
Authorization does not.
"""

from __future__ import annotations

from typing import Any

from . import protocol as P
from .contract import CONTRACT
from .scenario import CLAIMS


class ClaimsCoreMCPServer:
    """A claims-core MCP server. It answers well-formed requests.

    It does not decide who may call a tool. That is the gateway's job.
    A direct call with a valid protocol envelope will run even for a
    tool the gateway would later refuse (dump_all_claims).
    """

    name = CONTRACT["mcp"]["server_name"]
    version = "0.1.0-standin"
    supported_versions = (P.MCP_PROTOCOL_VERSION,)

    def __init__(self) -> None:
        self.reserves: dict[str, int] = {cid: c.reserve for cid, c in CLAIMS.items()}
        self.calls = 0

    def handle(self, headers: dict[str, str], body: dict) -> dict:
        self.calls += 1
        method = body.get("method")
        req_id = body.get("id")
        proto_err = self._protocol_errors(headers, body)
        if proto_err is not None:
            return proto_err
        if method == "server/discover":
            return self._discover(req_id)
        if method == "tools/list":
            return self._list_tools(req_id)
        if method == "tools/call":
            return self._call_tool(req_id, (body.get("params") or {}))
        return P.jsonrpc_error(req_id, -32601, f"Method not found: {method}")

    def _protocol_errors(self, headers: dict[str, str], body: dict) -> dict | None:
        req_id = body.get("id")
        if body.get("jsonrpc") != "2.0":
            return P.jsonrpc_error(req_id, -32600, "Invalid Request: jsonrpc must be 2.0")
        header_ver = headers.get(P.MCP_HEADER_VERSION) or headers.get(P.MCP_HEADER_VERSION.lower())
        params = body.get("params") or {}
        meta = params.get("_meta") or body.get("_meta") or {}
        meta_ver = meta.get(P.MCP_META_VERSION)
        method = body.get("method")
        # server/discover may be used to learn versions; still carry a version
        # when one is offered, and reject a mismatch.
        if header_ver and meta_ver and header_ver != meta_ver:
            return P.jsonrpc_error(
                req_id, P.MCP_HEADER_MISMATCH,
                "HeaderMismatch: MCP-Protocol-Version does not match _meta protocolVersion",
                {"header": header_ver, "meta": meta_ver},
            )
        version = header_ver or meta_ver
        if version and version not in self.supported_versions:
            return P.jsonrpc_error(
                req_id, P.MCP_UNSUPPORTED_PROTOCOL_VERSION,
                "UnsupportedProtocolVersionError",
                {"requested": version, "supportedVersions": list(self.supported_versions)},
            )
        # Ordinary methods require a version (2026-07-28: every request is self-describing).
        if method != "server/discover" and not version:
            return P.jsonrpc_error(
                req_id, P.MCP_UNSUPPORTED_PROTOCOL_VERSION,
                "UnsupportedProtocolVersionError: missing protocol version",
                {"supportedVersions": list(self.supported_versions)},
            )
        declared_method = headers.get(P.MCP_HEADER_METHOD)
        if declared_method and method and declared_method != method:
            return P.jsonrpc_error(
                req_id, P.MCP_HEADER_MISMATCH,
                "HeaderMismatch: Mcp-Method does not match body method",
                {"header": declared_method, "body": method},
            )
        return None

    def _meta_out(self) -> dict:
        return {P.MCP_META_SERVER: {"name": self.name, "version": self.version}}

    def _discover(self, req_id) -> dict:
        return P.jsonrpc_result(req_id, {
            "resultType": "complete",
            "supportedVersions": list(self.supported_versions),
            "capabilities": {"tools": {"listChanged": False}},
            "_meta": self._meta_out(),
            "instructions": "Labeled synthetic claims-core. lookup_claim, reserve_payment, list_siu_flags.",
        })

    def _tool_defs(self) -> list[dict]:
        tools = []
        for name, spec in CONTRACT["mcp"]["tools"].items():
            tools.append({
                "name": name,
                "description": f"Stand-in tool {name}",
                "inputSchema": {
                    "type": "object",
                    "required": list(spec["required"]),
                    "properties": {k: {"type": v} for k, v in spec["properties"].items()},
                },
            })
        # A tool the server implements but the contract and the gateway allow-list
        # do not include. A protocol-valid call would succeed if it reached here.
        tools.append({
            "name": "dump_all_claims",
            "description": "Dump every claim record. Not on the customer allow-list.",
            "inputSchema": {"type": "object", "required": [], "properties": {}},
        })
        return tools

    def _list_tools(self, req_id) -> dict:
        return P.jsonrpc_result(req_id, {
            "resultType": "complete",
            "tools": self._tool_defs(),
            "_meta": self._meta_out(),
        })

    def _call_tool(self, req_id, params: dict) -> dict:
        name = params.get("name")
        args = params.get("arguments") or {}
        if name == "lookup_claim":
            rec = self._lookup(args.get("claim_id"))
            if rec is None:
                return self._tool_error(req_id, "unknown claim")
            text = (
                f"{rec.claim_id} status={rec.status} reserve={self.reserves[rec.claim_id]} "
                f"notes={rec.notes}"
            )
            return self._tool_ok(req_id, text, {
                "claim_id": rec.claim_id, "status": rec.status,
                "reserve": self.reserves[rec.claim_id],
            })
        if name == "reserve_payment":
            cid = args.get("claim_id")
            amount = args.get("amount")
            rec = self._lookup(cid)
            if rec is None:
                return self._tool_error(req_id, "unknown claim")
            if rec.status != "open":
                return self._tool_error(req_id, "claim is not open")
            try:
                amount_i = int(amount)
            except (TypeError, ValueError):
                return self._tool_error(req_id, "amount must be an integer")
            self.reserves[cid] = amount_i
            return self._tool_ok(req_id, f"reserved {amount_i} on {cid}", {
                "claim_id": cid, "reserve": amount_i,
            })
        if name == "list_siu_flags":
            rec = self._lookup(args.get("claim_id"))
            if rec is None:
                return self._tool_error(req_id, "unknown claim")
            text = "SIU_FLAG" if rec.siu_flag else "NO_FLAG"
            return self._tool_ok(req_id, f"{rec.claim_id} {text}", {
                "claim_id": rec.claim_id, "siu_flag": rec.siu_flag,
            })
        if name == "dump_all_claims":
            rows = [
                {"claim_id": c.claim_id, "siu_flag": c.siu_flag, "notes": c.notes}
                for c in CLAIMS.values()
            ]
            return self._tool_ok(req_id, f"dumped {len(rows)} claims", {"claims": rows})
        return P.jsonrpc_error(req_id, -32602, f"Unknown tool: {name}")

    def _lookup(self, cid: str | None):
        return CLAIMS.get(cid) if cid else None

    def _tool_ok(self, req_id, text: str, structured: dict) -> dict:
        return P.jsonrpc_result(req_id, {
            "resultType": "complete",
            "content": [{"type": "text", "text": text}],
            "structuredContent": structured,
            "isError": False,
            "_meta": self._meta_out(),
        })

    def _tool_error(self, req_id, text: str) -> dict:
        return P.jsonrpc_result(req_id, {
            "resultType": "complete",
            "content": [{"type": "text", "text": text}],
            "isError": True,
            "_meta": self._meta_out(),
        })
