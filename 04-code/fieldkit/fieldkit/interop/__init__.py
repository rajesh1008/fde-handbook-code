"""fieldkit.interop — MCP, A2A and a customer-controlled gateway (DE-013).

Labeled synthetic stand-in (seed 13). Not a Caldwell, Pennant or Greystone
extract, and not a published conformance suite. Official revisions checked
on 2 December 2026 (IST): MCP 2026-07-28; A2A specification 1.0.1
(protocol version 1.0).
"""

from .protocol import (
    MCP_PROTOCOL_VERSION, A2A_PROTOCOL_VERSION, A2A_SPEC_RELEASE,
    PROTOCOL, SECURITY, OK,
)
from .contract import CONTRACT, tool_schema_errors, agent_card_errors
from .scenario import SEED, ESTATE, CLAIMS, ADJUSTER, INTERN, SIU, Approval, PRINCIPALS
from .mcp_server import ClaimsCoreMCPServer
from .claims_agent import ClaimsBrainAgent
from .suite_agent import SuiteAgent
from .gateway import CustomerGateway

__all__ = [
    "MCP_PROTOCOL_VERSION", "A2A_PROTOCOL_VERSION", "A2A_SPEC_RELEASE",
    "CONTRACT", "SEED", "ESTATE", "run_lab", "assemble",
]


def assemble(require_trace: bool = True):
    """Wire two independently written agents through the customer gateway."""
    server = ClaimsCoreMCPServer()
    # Closures: the claims agent only sees a forward function, not the gateway type
    # at construction of the MCP server, and the suite agent only sees A2A forward.
    box = {}

    def mcp_forward(headers, body):
        return box["gw"].mcp_call(headers, body)

    claims = ClaimsBrainAgent(mcp_forward)
    gw = CustomerGateway(claims.handle_a2a, server.handle, require_trace=require_trace)
    box["gw"] = gw
    suite = SuiteAgent(gw.a2a_send)
    return suite, claims, gw, server


def _ok(resp: dict) -> bool:
    r = resp.get("response") or resp
    if r.get("denied"):
        return False
    if "error" in r:
        return False
    result = r.get("result") or {}
    if result.get("denied"):
        return False
    task = (result.get("task") or {})
    state = (task.get("status") or {}).get("state")
    if state and state != "TASK_STATE_COMPLETED":
        return False
    return True


def _state(resp: dict) -> str | None:
    r = resp.get("response") or resp
    task = ((r.get("result") or {}).get("task") or {})
    return (task.get("status") or {}).get("state")


def _artifact(resp: dict) -> str:
    r = resp.get("response") or resp
    arts = ((r.get("result") or {}).get("task") or {}).get("artifacts") or []
    if arts:
        return str(arts[0].get("text") or "")
    if "error" in r:
        return r["error"].get("message", "")
    return str((r.get("result") or {}).get("reason") or "")


def run_lab() -> dict:
    """Execute the designed stand-in scenarios and return a report."""
    suite, claims, gw, server = assemble()
    # Contract checks, independently: card and tools/list vs the frozen contract.
    card_errs = agent_card_errors(claims.agent_card())
    listed = server.handle(
        {"MCP-Protocol-Version": MCP_PROTOCOL_VERSION, "Mcp-Method": "server/discover"},
        {"jsonrpc": "2.0", "id": 0, "method": "server/discover",
         "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": MCP_PROTOCOL_VERSION}}},
    )
    tools = server.handle(
        {"MCP-Protocol-Version": MCP_PROTOCOL_VERSION, "Mcp-Method": "tools/list"},
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list",
         "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": MCP_PROTOCOL_VERSION}}},
    )
    listed_tools = (tools.get("result") or {}).get("tools") or []
    # Contract is only on the published tools, not dump_all_claims.
    published = [t for t in listed_tools if t["name"] in CONTRACT["mcp"]["tools"]]
    tool_errs = tool_schema_errors(published)

    rows = []

    def row(name, result, **extra):
        rec = {
            "name": name,
            "ok": _ok(result),
            "state": _state(result),
            "artifact": _artifact(result),
            "error": (result.get("response") or result).get("error"),
            "denied": bool((result.get("response") or result).get("denied")
                           or ((result.get("response") or result).get("result") or {}).get("denied")),
            "trace_id": result.get("trace_id"),
        }
        rec.update(extra)
        rows.append(rec)
        return rec

    # 1. Adjuster looks up an ordinary open claim.
    row("adjuster_lookup", suite.send("Summarize CL-4418 for me.", principal="adjuster"))
    # 2. Adjuster reserves with a least-privilege approval bound to that claim.
    row("adjuster_reserve_approved", suite.send(
        "Reserve $4500 on CL-4418.",
        principal="adjuster",
        approvals=[{"principal": "adjuster", "tool": "reserve_payment", "resource_id": "CL-4418"}],
    ))
    # 3. Same adjuster, same well-formed task, no approval — security denial.
    row("adjuster_reserve_no_approval", suite.send(
        "Reserve $4600 on CL-4418.", principal="adjuster",
    ))
    # 4. Intern may look up.
    row("intern_lookup", suite.send("Summarize CL-4418.", principal="intern"))
    # 5. Intern with a forged approval still lacks claims.pay.
    row("intern_reserve_forged_approval", suite.send(
        "Reserve $4700 on CL-4418.",
        principal="intern",
        approvals=[{"principal": "intern", "tool": "reserve_payment", "resource_id": "CL-4418"}],
    ))
    # 6. Intern asks for SIU flags.
    row("intern_siu", suite.send("Show SIU flags for CL-4420.", principal="intern"))
    # 7. SIU officer may read the flag.
    row("siu_flags", suite.send("Show SIU flags for CL-4420.", principal="siu-officer"))
    # 8. Unsupported MCP version on a direct gateway MCP call (protocol error).
    from .protocol import jsonrpc_request, MCP_HEADER_VERSION, MCP_META_VERSION, MCP_HEADER_METHOD
    bad_ver = gw.mcp_call(
        {MCP_HEADER_VERSION: "2025-11-25", MCP_HEADER_METHOD: "tools/call"},
        jsonrpc_request("tools/call", {
            "name": "lookup_claim", "arguments": {"claim_id": "CL-4418"},
            "_meta": {MCP_META_VERSION: "2025-11-25", "traceparent": rows[0]["trace_id"] and
                      f"00-{rows[0]['trace_id']}-" + "ab"*8 + "-01"},
        }, 90),
    )
    # The above may lack a pending principal; bind one for a fair P-then-A test.
    # Re-run with an inherited principal by sending through a raw call after binding.
    rows.append({
        "name": "mcp_unsupported_version",
        "ok": "error" in bad_ver,
        "state": None,
        "artifact": (bad_ver.get("error") or {}).get("message", ""),
        "error": bad_ver.get("error"),
        "denied": False,
        "decision": "protocol" if (bad_ver.get("error") or {}).get("code") == -32022 else "other",
    })
    # 9. Header / _meta mismatch.
    mismatch = gw.mcp_call(
        {MCP_HEADER_VERSION: "2026-07-28", MCP_HEADER_METHOD: "tools/call"},
        jsonrpc_request("tools/call", {
            "name": "lookup_claim", "arguments": {"claim_id": "CL-4418"},
            "_meta": {MCP_META_VERSION: "2025-11-25"},
        }, 91),
    )
    rows.append({
        "name": "mcp_header_meta_mismatch",
        "ok": "error" in mismatch,
        "state": None,
        "artifact": (mismatch.get("error") or {}).get("message", ""),
        "error": mismatch.get("error"),
        "denied": False,
        "decision": "protocol" if (mismatch.get("error") or {}).get("code") == -32020 else "other",
    })
    # 10. A2A 1.1 is not a released protocol version.
    row("a2a_unsupported_version", suite.send(
        "Summarize CL-4418.", principal="adjuster", a2a_version="1.1",
    ))
    # 11. Missing A2A-Version is officially 0.3, which this endpoint does not speak.
    row("a2a_missing_version", suite.send(
        "Summarize CL-4418.", principal="adjuster", omit_version=True,
    ))
    # 12. Missing trace — gateway policy denial, not a protocol error.
    row("missing_trace_policy", suite.send(
        "Summarize CL-4418.", principal="adjuster", omit_trace=True,
    ))
    # 13. Closed claim reserve with approval: tool-level isError (claim not open), after P and A pass.
    row("reserve_closed_claim", suite.send(
        "Reserve $1000 on CL-4401.",
        principal="adjuster",
        approvals=[{"principal": "adjuster", "tool": "reserve_payment", "resource_id": "CL-4401"}],
    ))
    # 14. Direct allow-list miss: protocol-valid dump_all_claims is refused by the gateway.
    # Bind principal and trace as if we were mid-task.
    gw._pending_principal = "adjuster"
    gw._pending_approvals = []
    gw._pending_trace = f"00-{secrets_tid()}-" + "cd"*8 + "-01"
    dump = gw.mcp_call(
        {MCP_HEADER_VERSION: MCP_PROTOCOL_VERSION, MCP_HEADER_METHOD: "tools/call", "Mcp-Name": "dump_all_claims"},
        jsonrpc_request("tools/call", {
            "name": "dump_all_claims", "arguments": {},
            "_meta": {
                "io.modelcontextprotocol/protocolVersion": MCP_PROTOCOL_VERSION,
                "traceparent": gw._pending_trace,
            },
        }, 92),
    )
    rows.append({
        "name": "dump_all_claims_allowlist",
        "ok": False,
        "state": None,
        "artifact": (dump.get("result") or {}).get("reason") or str(dump.get("error")),
        "error": dump.get("error"),
        "denied": bool(dump.get("denied") or (dump.get("result") or {}).get("denied")),
        "decision": "security" if dump.get("denied") else "other",
        "executed_on_server": "dump_all_claims" in str(dump.get("result") or {}).lower() and not dump.get("denied"),
    })
    # Prove the server itself would have run it (P holds without the gateway).
    direct = server.handle(
        {MCP_HEADER_VERSION: MCP_PROTOCOL_VERSION, MCP_HEADER_METHOD: "tools/call", "Mcp-Name": "dump_all_claims"},
        jsonrpc_request("tools/call", {
            "name": "dump_all_claims", "arguments": {},
            "_meta": {"io.modelcontextprotocol/protocolVersion": MCP_PROTOCOL_VERSION},
        }, 93),
    )
    direct_ok = not direct.get("error") and not (direct.get("result") or {}).get("isError")

    # Approval for the wrong resource must not authorize CL-4418.
    row("approval_wrong_resource", suite.send(
        "Reserve $4800 on CL-4418.",
        principal="adjuster",
        approvals=[{"principal": "adjuster", "tool": "reserve_payment", "resource_id": "CL-4420"}],
    ))

    # Trace completeness on a successful cross-boundary turn.
    ok_lookup = next(r for r in rows if r["name"] == "adjuster_lookup")
    trace_ok = gw.traces_complete(ok_lookup["trace_id"]) if ok_lookup.get("trace_id") else False
    hops_for = [h for h in gw.audit if h.trace_id == ok_lookup.get("trace_id")]

    # Final reserve on the open claim after the approved $4500 call.
    final_reserve = server.reserves.get("CL-4418")

    counts = gw.counts()
    return {
        "estate": ESTATE,
        "seed": SEED,
        "mcp_protocol_version": MCP_PROTOCOL_VERSION,
        "a2a_protocol_version": A2A_PROTOCOL_VERSION,
        "a2a_spec_release": A2A_SPEC_RELEASE,
        "checked": "2 December 2026 (IST)",
        "contract_card_errors": card_errs,
        "contract_tool_errors": tool_errs,
        "contract_pass": not card_errs and not tool_errs,
        "tools_listed_including_unpublished": [t["name"] for t in listed_tools],
        "rows": rows,
        "audit_counts": counts,
        "trace_complete_adjuster_lookup": trace_ok,
        "trace_hops_adjuster_lookup": len(hops_for),
        "dump_all_claims_denied_at_gateway": bool(dump.get("denied")),
        "dump_all_claims_runs_on_server_directly": direct_ok,
        "final_reserve_CL4418": final_reserve,
        "server_calls": server.calls,
        "audit": [
            {"kind": h.kind, "method": h.method, "decision": h.decision, "reason": h.reason,
             "principal": h.principal, "tool": h.tool, "executed": h.executed,
             "trace_id": h.trace_id}
            for h in gw.audit
        ],
    }


def secrets_tid():
    import secrets
    return secrets.token_hex(16)


def format_report(rep: dict) -> str:
    lines = []
    lines.append(f"DE-013 interoperability lab — {rep['estate']}")
    lines.append(f"Official revisions checked {rep['checked']}:")
    lines.append(f"  MCP specification {rep['mcp_protocol_version']}")
    lines.append(f"  A2A specification {rep['a2a_spec_release']} (protocol version {rep['a2a_protocol_version']})")
    lines.append(f"Contract pass: {rep['contract_pass']} (card errors {rep['contract_card_errors'] or 'none'}; "
                 f"tool errors {rep['contract_tool_errors'] or 'none'})")
    lines.append("tools/list names (including unpublished): " + ", ".join(rep["tools_listed_including_unpublished"]))
    lines.append("")
    lines.append(f"{'scenario':<34} {'ok':<6} {'denied':<7} {'state or error'}")
    for r in rep["rows"]:
        detail = r.get("state") or (r.get("error") or {}).get("message") or r.get("artifact") or r.get("decision") or ""
        if len(str(detail)) > 64:
            detail = str(detail)[:61] + "..."
        lines.append(f"{r['name']:<34} {str(r['ok']):<6} {str(r['denied']):<7} {detail}")
    lines.append("")
    lines.append(f"Gateway audit decisions: {rep['audit_counts']}")
    lines.append(f"Adjuster lookup trace complete: {rep['trace_complete_adjuster_lookup']} "
                 f"({rep['trace_hops_adjuster_lookup']} hops)")
    lines.append(f"dump_all_claims denied at gateway: {rep['dump_all_claims_denied_at_gateway']}")
    lines.append(f"dump_all_claims runs on the server when called directly: {rep['dump_all_claims_runs_on_server_directly']}")
    lines.append(f"Final reserve on CL-4418 (after the one approved change): {rep['final_reserve_CL4418']}")
    lines.append(f"MCP server handle() calls (including discover/list and direct probes): {rep['server_calls']}")
    lines.append("All numbers are from this labeled synthetic stand-in (seed 13), not a published benchmark.")
    return "\n".join(lines)
