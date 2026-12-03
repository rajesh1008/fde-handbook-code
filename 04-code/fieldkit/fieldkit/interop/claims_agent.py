"""Independently written claims-brain agent.

It speaks A2A to callers and MCP to the claims-core server. It does not import
suite_agent. It does not authorize tools; it asks the gateway to forward MCP
calls and honors a refusal.
"""

from __future__ import annotations

import secrets
from typing import Any, Callable

from . import protocol as P
from .contract import CONTRACT
from .scenario import CLAIMS

MCPForward = Callable[[dict, dict], dict]


class ClaimsBrainAgent:
    """A2A endpoint for the Northline claims brain (labeled synthetic)."""

    def __init__(self, mcp_forward: MCPForward, client_name: str = "northline-claims-brain") -> None:
        self.mcp_forward = mcp_forward
        self.client_name = client_name
        self.tasks: dict[str, dict] = {}
        self.req_n = 0

    def agent_card(self) -> dict:
        return {
            "name": CONTRACT["a2a"]["agent_name"],
            "description": "Labeled synthetic claims brain. Summarize or reserve a claim.",
            "version": "0.1.0-standin",
            "protocolVersion": P.A2A_PROTOCOL_VERSION,
            "capabilities": {
                "streaming": False,
                "pushNotifications": False,
                "extendedAgentCard": False,
            },
            "defaultInputModes": ["text/plain", "application/json"],
            "defaultOutputModes": ["application/json"],
            "skills": [{
                "id": CONTRACT["a2a"]["skill_id"],
                "name": "Summarize or reserve a claim",
                "description": "Look up a claim and, when asked and approved, change its reserve.",
            }],
            "supportedInterfaces": [{
                "transport": "JSONRPC",
                "url": "standin://northline/claims-brain",
            }],
        }

    def handle_a2a(self, headers: dict[str, str], body: dict) -> dict:
        method = body.get("method")
        req_id = body.get("id")
        if body.get("jsonrpc") != "2.0":
            return P.jsonrpc_error(req_id, -32600, "Invalid Request")
        # Version check is the gateway's first protocol job, but a well-behaved
        # endpoint also refuses an unsupported Major.Minor itself.
        ver = headers.get(P.A2A_HEADER_VERSION, "")
        if ver == "":
            ver = "0.3"  # official rule: empty A2A-Version is 0.3
        if ver != P.A2A_PROTOCOL_VERSION:
            return P.jsonrpc_error(
                req_id, P.A2A_VERSION_NOT_SUPPORTED,
                "VersionNotSupportedError",
                {"requested": ver, "supported": [P.A2A_PROTOCOL_VERSION]},
            )
        if method == "SendMessage":
            return self._send(req_id, body.get("params") or {}, headers)
        if method == "GetTask":
            tid = (body.get("params") or {}).get("name") or (body.get("params") or {}).get("id")
            task = self.tasks.get(tid)
            if not task:
                return P.jsonrpc_error(req_id, P.A2A_TASK_NOT_FOUND, "TaskNotFoundError")
            return P.jsonrpc_result(req_id, {"task": task})
        if method == "CancelTask":
            tid = (body.get("params") or {}).get("name") or (body.get("params") or {}).get("id")
            task = self.tasks.get(tid)
            if not task:
                return P.jsonrpc_error(req_id, P.A2A_TASK_NOT_FOUND, "TaskNotFoundError")
            if task["status"]["state"] in P.TERMINAL_STATES:
                return P.jsonrpc_error(req_id, P.A2A_UNSUPPORTED_OPERATION, "UnsupportedOperationError: terminal state")
            task["status"]["state"] = P.TASK_STATE_CANCELED
            return P.jsonrpc_result(req_id, {"task": task})
        return P.jsonrpc_error(req_id, -32601, f"Method not found: {method}")

    def _send(self, req_id, params: dict, headers: dict) -> dict:
        task_id = "task-" + secrets.token_hex(8)
        text = self._message_text(params)
        intent = self._parse_intent(text)
        traceparent = self._trace_from(params, headers)
        task = {
            "id": task_id,
            "contextId": params.get("contextId") or "ctx-standin",
            "status": {"state": P.TASK_STATE_SUBMITTED},
            "history": [],
            "artifacts": [],
        }
        self.tasks[task_id] = task
        task["status"]["state"] = P.TASK_STATE_WORKING
        if intent is None:
            task["status"]["state"] = P.TASK_STATE_REJECTED
            task["artifacts"] = [{"text": "Could not parse a claim id or intent."}]
            return P.jsonrpc_result(req_id, {"task": task})
        action, cid, amount = intent
        mcp_hops = []
        lookup = self._mcp("lookup_claim", {"claim_id": cid}, traceparent, mcp_hops)
        if self._mcp_failed(lookup):
            task["status"]["state"] = P.TASK_STATE_FAILED
            task["artifacts"] = [{"text": "lookup_claim was not executed", "mcp": mcp_hops}]
            return P.jsonrpc_result(req_id, {"task": task})
        summary = self._result_text(lookup)
        if action == "reserve":
            reserve = self._mcp(
                "reserve_payment", {"claim_id": cid, "amount": amount},
                traceparent, mcp_hops,
            )
            if self._mcp_failed(reserve):
                # A security refusal is not a protocol failure of the A2A task
                # envelope; the task records that the tool was denied.
                reason = self._deny_reason(reserve)
                task["status"]["state"] = P.TASK_STATE_FAILED
                task["artifacts"] = [{"text": f"lookup ok; reserve denied: {reason}", "mcp": mcp_hops}]
                return P.jsonrpc_result(req_id, {"task": task})
            summary = summary + " | " + self._result_text(reserve)
        elif action == "siu":
            flags = self._mcp("list_siu_flags", {"claim_id": cid}, traceparent, mcp_hops)
            if self._mcp_failed(flags):
                task["status"]["state"] = P.TASK_STATE_FAILED
                task["artifacts"] = [{"text": f"lookup ok; siu denied: {self._deny_reason(flags)}", "mcp": mcp_hops}]
                return P.jsonrpc_result(req_id, {"task": task})
            summary = summary + " | " + self._result_text(flags)
        task["status"]["state"] = P.TASK_STATE_COMPLETED
        task["artifacts"] = [{"text": summary, "mcp": mcp_hops}]
        return P.jsonrpc_result(req_id, {"task": task})

    def _mcp(self, tool: str, args: dict, traceparent: str | None, hops: list) -> dict:
        self.req_n += 1
        params = {
            "name": tool,
            "arguments": args,
            "_meta": {
                P.MCP_META_VERSION: P.MCP_PROTOCOL_VERSION,
                P.MCP_META_CLIENT: {"name": self.client_name, "version": "0.1.0-standin"},
                P.MCP_META_CAPS: {"extensions": {}},
            },
        }
        if traceparent:
            params["_meta"]["traceparent"] = traceparent
        headers = {
            P.MCP_HEADER_VERSION: P.MCP_PROTOCOL_VERSION,
            P.MCP_HEADER_METHOD: "tools/call",
            P.MCP_HEADER_NAME: tool,
        }
        body = P.jsonrpc_request("tools/call", params, self.req_n)
        resp = self.mcp_forward(headers, body)
        hops.append({"tool": tool, "response": resp})
        return resp

    def _mcp_failed(self, resp: dict) -> bool:
        if "error" in resp:
            return True
        result = resp.get("result") or {}
        if result.get("isError"):
            return True
        # Gateway wraps security denials as a result with denied=True or an error.
        if resp.get("denied") or (result.get("denied")):
            return True
        return False

    def _deny_reason(self, resp: dict) -> str:
        if "error" in resp:
            return resp["error"].get("message", "error")
        result = resp.get("result") or {}
        return result.get("reason") or result.get("content", [{}])[0].get("text", "denied")

    def _result_text(self, resp: dict) -> str:
        result = resp.get("result") or {}
        content = result.get("content") or []
        if content:
            return content[0].get("text", "")
        return str(result.get("structuredContent") or "")

    def _message_text(self, params: dict) -> str:
        msg = params.get("message") or params.get("request") or params
        parts = msg.get("parts") or msg.get("content") or []
        texts = []
        for part in parts if isinstance(parts, list) else [parts]:
            if isinstance(part, dict):
                if "text" in part:
                    texts.append(str(part["text"]))
                elif "text" in (part.get("textPart") or {}):
                    texts.append(part["textPart"]["text"])
        if not texts and isinstance(params.get("text"), str):
            texts.append(params["text"])
        return " ".join(texts)

    def _parse_intent(self, text: str) -> tuple[str, str, int | None] | None:
        import re
        m = re.search(r"CL-\d+", text.upper())
        if not m:
            return None
        cid = m.group(0)
        if cid not in CLAIMS:
            return ("lookup", cid, None)  # lookup will fail as unknown? actually CLAIMS only has 3. Keep as lookup.
        amount = None
        am = re.search(r"\$?\s*(\d{3,6})", text.replace(",", ""))
        if am and "reserve" in text.lower():
            amount = int(am.group(1))
        if "siu" in text.lower() or "flag" in text.lower():
            return ("siu", cid, None)
        if "reserve" in text.lower():
            return ("reserve", cid, amount if amount is not None else CLAIMS[cid].reserve)
        return ("lookup", cid, None)

    def _trace_from(self, params: dict, headers: dict) -> str | None:
        meta = params.get("metadata") or {}
        return meta.get("traceparent") or headers.get("traceparent")
