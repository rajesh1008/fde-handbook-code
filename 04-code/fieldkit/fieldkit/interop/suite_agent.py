"""Independently written suite-side agent.

It discovers an Agent Card and sends A2A tasks. It does not import
claims_agent, mcp_server, or the claims-core records. The only shared
document is the frozen contract (skill id, protocol version).
"""

from __future__ import annotations

import secrets
from typing import Callable

from . import protocol as P
from .contract import CONTRACT

A2AForward = Callable[[dict, dict], dict]


class SuiteAgent:
    def __init__(self, a2a_forward: A2AForward, name: str = "suite-assistant-standin") -> None:
        self.a2a_forward = a2a_forward
        self.name = name
        self.n = 0

    def expected_skill(self) -> str:
        return CONTRACT["a2a"]["skill_id"]

    def expected_protocol(self) -> str:
        return CONTRACT["a2a"]["protocol_version"]

    def send(
        self,
        text: str,
        *,
        principal: str,
        approvals: list | None = None,
        trace_id: str | None = None,
        a2a_version: str | None = None,
        omit_version: bool = False,
        omit_trace: bool = False,
        content_type: str | None = None,
    ) -> dict:
        self.n += 1
        tid = trace_id or secrets.token_hex(16)
        span = secrets.token_hex(8)
        traceparent = P.make_traceparent(tid, span)
        headers = {
            "Accept": P.A2A_CONTENT_TYPE,
            "Content-Type": content_type or P.A2A_CONTENT_TYPE,
            "X-Principal": principal,
        }
        if not omit_version:
            headers[P.A2A_HEADER_VERSION] = a2a_version if a2a_version is not None else P.A2A_PROTOCOL_VERSION
        params = {
            "message": {
                "messageId": f"msg-{self.n}",
                "role": "ROLE_USER",
                "parts": [{"text": text}],
            },
            "configuration": {"return_immediately": False},
            "metadata": {
                "principal": principal,
                "calling_agent": self.name,
                "approvals": list(approvals or []),
            },
        }
        if not omit_trace:
            params["metadata"]["traceparent"] = traceparent
            headers["traceparent"] = traceparent
        body = P.jsonrpc_request("SendMessage", params, self.n)
        resp = self.a2a_forward(headers, body)
        return {
            "trace_id": tid,
            "traceparent": None if omit_trace else traceparent,
            "request": {"headers": headers, "body": body},
            "response": resp,
        }
