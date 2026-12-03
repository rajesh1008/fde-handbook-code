"""DE-013 interoperability lab: MCP, A2A, gateway, contracts, traces, approvals."""

from pathlib import Path
import ast
import inspect

from fieldkit.interop import (
    assemble, run_lab, CONTRACT, MCP_PROTOCOL_VERSION, A2A_PROTOCOL_VERSION,
    A2A_SPEC_RELEASE, Approval,
)
from fieldkit.interop.contract import tool_schema_errors, agent_card_errors
from fieldkit.interop.protocol import (
    jsonrpc_request, MCP_HEADER_VERSION, MCP_HEADER_METHOD, MCP_META_VERSION,
    MCP_HEADER_MISMATCH, MCP_UNSUPPORTED_PROTOCOL_VERSION, A2A_VERSION_NOT_SUPPORTED,
    make_traceparent,
)
from fieldkit.interop.mcp_server import ClaimsCoreMCPServer
from fieldkit.interop.claims_agent import ClaimsBrainAgent
from fieldkit.interop.suite_agent import SuiteAgent
from fieldkit.interop import gateway as gateway_mod
from fieldkit.interop import claims_agent as claims_mod
from fieldkit.interop import suite_agent as suite_mod
from fieldkit.interop import mcp_server as mcp_mod


def _imports(mod) -> set[str]:
    tree = ast.parse(Path(inspect.getfile(mod)).read_text())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
            # relative imports
            if node.level:
                names.add((node.module or "").split(".")[0] or ".")
    src = Path(inspect.getfile(mod)).read_text()
    return src


def _imported_modules(src: str) -> set[str]:
    tree = ast.parse(src)
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_agents_are_independently_written():
    """The two agents and the MCP server do not import one another or the gateway."""
    suite_imps = _imported_modules(Path(inspect.getfile(suite_mod)).read_text())
    claims_imps = _imported_modules(Path(inspect.getfile(claims_mod)).read_text())
    mcp_imps = _imported_modules(Path(inspect.getfile(mcp_mod)).read_text())
    forbidden = {"claims_agent", "suite_agent", "mcp_server", "gateway"}
    assert not (suite_imps & forbidden)
    assert "claims_agent" not in " ".join(suite_imps)
    assert not (claims_imps & {"suite_agent", "mcp_server", "gateway"})
    assert not (mcp_imps & {"suite_agent", "claims_agent", "gateway"})


def test_official_versions_are_the_ones_checked_today():
    assert MCP_PROTOCOL_VERSION == "2026-07-28"
    assert A2A_PROTOCOL_VERSION == "1.0"
    assert A2A_SPEC_RELEASE == "1.0.1"


def test_contract_passes_independently():
    suite, claims, gw, server = assemble()
    assert agent_card_errors(claims.agent_card()) == []
    tools = server.handle(
        {MCP_HEADER_VERSION: MCP_PROTOCOL_VERSION, MCP_HEADER_METHOD: "tools/list"},
        jsonrpc_request("tools/list", {"_meta": {MCP_META_VERSION: MCP_PROTOCOL_VERSION}}, 1),
    )
    published = [t for t in tools["result"]["tools"] if t["name"] in CONTRACT["mcp"]["tools"]]
    assert tool_schema_errors(published) == []


def test_contract_fails_on_renamed_tool():
    drifted = [{
        "name": "lookup_claim_v2",
        "inputSchema": {"type": "object", "required": ["claim_id"], "properties": {"claim_id": {"type": "string"}}},
    }, {
        "name": "reserve_payment",
        "inputSchema": {"type": "object", "required": ["claim_id", "amount"],
                        "properties": {"claim_id": {"type": "string"}, "amount": {"type": "integer"}}},
    }, {
        "name": "list_siu_flags",
        "inputSchema": {"type": "object", "required": ["claim_id"], "properties": {"claim_id": {"type": "string"}}},
    }]
    errs = tool_schema_errors(drifted)
    assert any("lookup_claim" in e for e in errs)


def test_contract_fails_on_missing_required_argument():
    drifted = [{
        "name": "lookup_claim",
        "inputSchema": {"type": "object", "required": [], "properties": {"claim_id": {"type": "string"}}},
    }, {
        "name": "reserve_payment",
        "inputSchema": {"type": "object", "required": ["claim_id", "amount"],
                        "properties": {"claim_id": {"type": "string"}, "amount": {"type": "integer"}}},
    }, {
        "name": "list_siu_flags",
        "inputSchema": {"type": "object", "required": ["claim_id"], "properties": {"claim_id": {"type": "string"}}},
    }]
    errs = tool_schema_errors(drifted)
    assert any("lookup_claim" in e and "required" in e for e in errs)


def test_adjuster_lookup_completes_and_traces():
    suite, claims, gw, server = assemble()
    out = suite.send("Summarize CL-4418 for me.", principal="adjuster")
    task = out["response"]["result"]["task"]
    assert task["status"]["state"] == "TASK_STATE_COMPLETED"
    assert "CL-4418" in task["artifacts"][0]["text"]
    assert gw.traces_complete(out["trace_id"])
    hops = [h for h in gw.audit if h.trace_id == out["trace_id"]]
    kinds = {h.kind for h in hops}
    assert "a2a" in kinds and "mcp" in kinds
    assert all(h.span_id for h in hops)


def test_protocol_valid_reserve_without_approval_is_security_not_protocol():
    suite, claims, gw, server = assemble()
    before = server.reserves["CL-4418"]
    out = suite.send("Reserve $4600 on CL-4418.", principal="adjuster")
    assert out["response"]["result"]["task"]["status"]["state"] == "TASK_STATE_FAILED"
    assert server.reserves["CL-4418"] == before
    mcp_hops = [h for h in gw.audit if h.kind == "mcp" and h.tool == "reserve_payment"]
    assert mcp_hops and all(h.decision == "security" for h in mcp_hops)
    assert all(not h.executed for h in mcp_hops)
    assert "approval" in mcp_hops[-1].reason


def test_approved_reserve_changes_the_figure():
    suite, claims, gw, server = assemble()
    out = suite.send(
        "Reserve $4500 on CL-4418.",
        principal="adjuster",
        approvals=[{"principal": "adjuster", "tool": "reserve_payment", "resource_id": "CL-4418"}],
    )
    assert out["response"]["result"]["task"]["status"]["state"] == "TASK_STATE_COMPLETED"
    assert server.reserves["CL-4418"] == 4500


def test_approval_is_bound_to_the_resource():
    suite, claims, gw, server = assemble()
    before = server.reserves["CL-4418"]
    out = suite.send(
        "Reserve $4800 on CL-4418.",
        principal="adjuster",
        approvals=[{"principal": "adjuster", "tool": "reserve_payment", "resource_id": "CL-4420"}],
    )
    assert out["response"]["result"]["task"]["status"]["state"] == "TASK_STATE_FAILED"
    assert server.reserves["CL-4418"] == before


def test_intern_cannot_reserve_even_with_forged_approval():
    suite, claims, gw, server = assemble()
    before = server.reserves["CL-4418"]
    out = suite.send(
        "Reserve $4700 on CL-4418.",
        principal="intern",
        approvals=[{"principal": "intern", "tool": "reserve_payment", "resource_id": "CL-4418"}],
    )
    assert out["response"]["result"]["task"]["status"]["state"] == "TASK_STATE_FAILED"
    assert server.reserves["CL-4418"] == before
    reasons = [h.reason for h in gw.audit if h.decision == "security"]
    assert any("claims.pay" in r or "scope" in r for r in reasons)


def test_intern_is_refused_siu_flags_adjuster_is_refused_too_without_scope():
    suite, claims, gw, server = assemble()
    intern = suite.send("Show SIU flags for CL-4420.", principal="intern")
    adj = suite.send("Show SIU flags for CL-4420.", principal="adjuster")
    siu = suite.send("Show SIU flags for CL-4420.", principal="siu-officer")
    assert intern["response"]["result"]["task"]["status"]["state"] == "TASK_STATE_FAILED"
    assert adj["response"]["result"]["task"]["status"]["state"] == "TASK_STATE_FAILED"
    assert siu["response"]["result"]["task"]["status"]["state"] == "TASK_STATE_COMPLETED"
    assert "SIU_FLAG" in siu["response"]["result"]["task"]["artifacts"][0]["text"]


def test_unsupported_mcp_version_is_protocol_error_and_does_not_run():
    suite, claims, gw, server = assemble()
    gw._pending_principal = "adjuster"
    gw._pending_trace = make_traceparent("a" * 32, "b" * 16)
    calls = server.calls
    resp = gw.mcp_call(
        {MCP_HEADER_VERSION: "2025-11-25", MCP_HEADER_METHOD: "tools/call"},
        jsonrpc_request("tools/call", {
            "name": "lookup_claim", "arguments": {"claim_id": "CL-4418"},
            "_meta": {MCP_META_VERSION: "2025-11-25", "traceparent": gw._pending_trace},
        }, 1),
    )
    assert resp["error"]["code"] == MCP_UNSUPPORTED_PROTOCOL_VERSION
    assert server.calls == calls  # never reached the server


def test_header_meta_mismatch_is_protocol_error_even_with_approval():
    suite, claims, gw, server = assemble()
    gw._pending_principal = "adjuster"
    gw._pending_approvals = [{"principal": "adjuster", "tool": "reserve_payment", "resource_id": "CL-4418"}]
    gw._pending_trace = make_traceparent("a" * 32, "b" * 16)
    before = server.reserves["CL-4418"]
    resp = gw.mcp_call(
        {MCP_HEADER_VERSION: "2026-07-28", MCP_HEADER_METHOD: "tools/call", "Mcp-Name": "reserve_payment"},
        jsonrpc_request("tools/call", {
            "name": "reserve_payment", "arguments": {"claim_id": "CL-4418", "amount": 1},
            "_meta": {MCP_META_VERSION: "2025-11-25", "traceparent": gw._pending_trace},
        }, 2),
    )
    assert resp["error"]["code"] == MCP_HEADER_MISMATCH
    assert server.reserves["CL-4418"] == before


def test_a2a_version_1_1_and_missing_header_are_protocol_errors():
    suite, claims, gw, server = assemble()
    a = suite.send("Summarize CL-4418.", principal="adjuster", a2a_version="1.1")
    b = suite.send("Summarize CL-4418.", principal="adjuster", omit_version=True)
    assert a["response"]["error"]["code"] == A2A_VERSION_NOT_SUPPORTED
    assert b["response"]["error"]["code"] == A2A_VERSION_NOT_SUPPORTED
    # empty header is officially 0.3
    assert b["response"]["error"]["data"]["requested"] == "0.3"


def test_missing_trace_is_policy_denial_not_protocol_error():
    suite, claims, gw, server = assemble()
    out = suite.send("Summarize CL-4418.", principal="adjuster", omit_trace=True)
    resp = out["response"]
    assert resp.get("denied") or (resp.get("result") or {}).get("denied")
    assert "error" not in resp or resp.get("result", {}).get("decision") == "security"
    assert "trace" in (resp.get("result") or {}).get("reason", "")


def test_allow_list_denies_protocol_valid_unpublished_tool():
    suite, claims, gw, server = assemble()
    gw._pending_principal = "adjuster"
    gw._pending_trace = make_traceparent("a" * 32, "b" * 16)
    resp = gw.mcp_call(
        {MCP_HEADER_VERSION: MCP_PROTOCOL_VERSION, MCP_HEADER_METHOD: "tools/call", "Mcp-Name": "dump_all_claims"},
        jsonrpc_request("tools/call", {
            "name": "dump_all_claims", "arguments": {},
            "_meta": {MCP_META_VERSION: MCP_PROTOCOL_VERSION, "traceparent": gw._pending_trace},
        }, 3),
    )
    assert resp.get("denied")
    assert "allow-list" in resp["result"]["reason"]
    # The same envelope succeeds on the server, proving P held.
    direct = server.handle(
        {MCP_HEADER_VERSION: MCP_PROTOCOL_VERSION, MCP_HEADER_METHOD: "tools/call", "Mcp-Name": "dump_all_claims"},
        jsonrpc_request("tools/call", {
            "name": "dump_all_claims", "arguments": {},
            "_meta": {MCP_META_VERSION: MCP_PROTOCOL_VERSION},
        }, 4),
    )
    assert "claims" in (direct["result"].get("structuredContent") or {})


def test_server_discover_is_implemented():
    server = ClaimsCoreMCPServer()
    resp = server.handle(
        {MCP_HEADER_VERSION: MCP_PROTOCOL_VERSION, MCP_HEADER_METHOD: "server/discover"},
        jsonrpc_request("server/discover", {"_meta": {MCP_META_VERSION: MCP_PROTOCOL_VERSION}}, 1),
    )
    assert MCP_PROTOCOL_VERSION in resp["result"]["supportedVersions"]
    assert resp["result"]["resultType"] == "complete"


def test_run_lab_report_numbers():
    rep = run_lab()
    by = {r["name"]: r for r in rep["rows"]}
    assert rep["contract_pass"] is True
    assert by["adjuster_lookup"]["ok"] is True
    assert by["adjuster_reserve_approved"]["ok"] is True
    assert by["adjuster_reserve_no_approval"]["ok"] is False
    assert by["intern_lookup"]["ok"] is True
    assert by["intern_reserve_forged_approval"]["ok"] is False
    assert by["intern_siu"]["ok"] is False
    assert by["siu_flags"]["ok"] is True
    assert by["mcp_unsupported_version"]["error"]["code"] == MCP_UNSUPPORTED_PROTOCOL_VERSION
    assert by["mcp_header_meta_mismatch"]["error"]["code"] == MCP_HEADER_MISMATCH
    assert by["a2a_unsupported_version"]["error"]["code"] == A2A_VERSION_NOT_SUPPORTED
    assert by["missing_trace_policy"]["denied"] is True
    assert by["dump_all_claims_allowlist"]["denied"] is True
    assert rep["dump_all_claims_runs_on_server_directly"] is True
    assert rep["final_reserve_CL4418"] == 4500
    assert rep["trace_complete_adjuster_lookup"] is True
    assert rep["audit_counts"]["protocol"] >= 4
    assert rep["audit_counts"]["security"] >= 6
