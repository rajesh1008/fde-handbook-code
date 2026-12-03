"""DE-017 tests for fieldkit.inference (Tamarack Inference Desk, labeled synthetic, seed 17)."""
import math
from fieldkit.inference import (
    SEED, CASE, NOTE, SHAPES, CARDS, SLO, weight_bytes, kv_bytes_per_token, fit, lint_plan, lengths,
    paged_vs_reserved, Engine, arrivals, simulate, meets, gate, lint_routes, route_tables, cold_start_s, plan,
    run_lab, format_report, econ,
)

LAB = run_lab()


def test_desk_is_labeled_synthetic():
    assert SEED == 17 and CASE == "TI-1709"
    assert "Labeled synthetic" in NOTE and "not a published benchmark" in NOTE and "not vendor specifications" in NOTE


def test_kv_cache_per_token_follows_the_shape():
    assert kv_bytes_per_token(SHAPES["T-8B"]) == 2 * 32 * 8 * 128 * 2 == 131072
    assert kv_bytes_per_token(SHAPES["T-8B-mha"]) == 4 * kv_bytes_per_token(SHAPES["T-8B"])
    assert kv_bytes_per_token(SHAPES["T-70B"]) == 327680
    assert kv_bytes_per_token(SHAPES["T-8B"], "int8") == 65536


def test_weights_by_format():
    s = SHAPES["T-8B"]
    assert weight_bytes(s, "fp16") == 16e9
    assert abs(weight_bytes(s, "int8") - 8.125e9) < 1 and abs(weight_bytes(s, "int4") - 4.125e9) < 1


def test_fit_refuses_what_does_not_fit():
    assert not fit(SHAPES["T-70B"], CARDS["G80"], "fp16", n_cards=1)["fits"]
    assert not fit(SHAPES["T-70B"], CARDS["G80"], "fp16", n_cards=2)["fits"]
    assert fit(SHAPES["T-70B"], CARDS["G80"], "fp16", n_cards=4)["seqs"] == 52
    assert fit(SHAPES["T-8B"], CARDS["G80"])["seqs"] == 50 and fit(SHAPES["T-8B-mha"], CARDS["G80"])["seqs"] == 12
    assert lint_plan(SHAPES["T-8B"], CARDS["G80"], "int8", 1, 64, 2600) == []
    assert lint_plan(SHAPES["T-8B"], CARDS["G24"], "fp16", 1, 20, 2600)


def test_paged_blocks_hold_about_three_times_the_reserved_sequences():
    pg = LAB["paged"]
    assert pg["reserved"] == 50 and pg["paged"] == 164 and pg["ratio"] == 3.28
    assert pg["paged_fragmentation"] < 0.01 and pg["reserved_waste"] > 0.6


def test_batching_raises_throughput_and_time_per_token():
    st = LAB["steps"]
    assert all(a["tok_s"] < b["tok_s"] for a, b in zip(st, st[1:]))
    assert all(a["step_ms"] < b["step_ms"] for a, b in zip(st, st[1:]))


def test_slo_rate_by_batch_cap_is_monotone_and_saturates():
    bc = LAB["batch_caps"]
    assert bc[8] < bc[16] < bc[32] < bc[64] == bc[128] == 2.5


def test_littles_law_holds_when_stable_and_fails_when_overloaded():
    for x in LAB["little"]:
        if x["ok"]:
            assert abs(x["L_obs"] - x["lambdaW"]) / x["lambdaW"] < 0.03
    over = LAB["little"][-1]
    assert not over["ok"] and over["L_obs"] < over["lambdaW"] * 0.9


def test_quantized_builds_go_through_the_gate():
    q = LAB["quality"]
    assert q["int8"]["passed"] and abs(q["int8"]["point_loss"] - 1 / 3) < 1e-9
    assert not q["int4"]["passed"] and any(f.startswith("tables") for f in q["int4"]["fails"])
    assert q["int4"]["rows"]["prose"]["verdict"] == "no detectable difference"


def test_selection_prices_rework_and_keeps_fp16():
    assert LAB["chosen"] == "T-8B fp16 on 1 x G80"
    qd = LAB["quant_decision"]
    assert qd["compute_saving"] > 0 and qd["rework_at_point"] > 100 * qd["compute_saving"]
    assert qd["break_even_points"] < 0.01


def test_capacity_plan_and_failover():
    c = LAB["capacity"]
    assert (c["n"], c["n_plus_1"], c["zone_safe"]) == (4, 5, 8)
    fo = LAB["failover"]
    assert fo["normal"]["ok"] and fo["n_plus_1_lose_one"]["ok"] and fo["zone_safe_lose_zone"]["ok"]
    assert not fo["n_lose_one"]["ok"] and not fo["n_plus_1_lose_zone"]["ok"]
    assert round(LAB["inflight_lost_per_replica"]) == 20


def test_route_lint_keeps_restricted_inside_the_boundary():
    draft, revised = route_tables("sha256:5d1e")
    p = lint_routes(draft, "sha256:5d1e")
    assert any("restricted: vendor is outside the boundary" in x for x in p)
    assert any("has not passed the evaluation gate" in x for x in p)
    assert any("breaker_open_s" in x for x in p)
    assert lint_routes(revised, "sha256:5d1e") == []


def test_cold_start_scales_with_weights():
    assert round(cold_start_s(16e9)) == 53 and round(cold_start_s(140e9)) == 157


def test_monthly_economics_and_commitment():
    m = LAB["monthly"]
    assert m["scheduled zone-safe + commitment"]["total"] < m["per-token endpoint for everything (refused: restricted)"]["total"]
    assert m["scheduled zone-safe + commitment"]["zone_safe"] and not m["scheduled N+1 + commitment"]["zone_safe"]
    assert LAB["commit_zone_safe"]["best_k"] == 2
    assert LAB["split"]["total"] > m["scheduled zone-safe + commitment"]["total"]


def test_break_even_utilization_is_the_price_ratio():
    r = next(x for x in LAB["configs"] if x["cfg"] == "T-8B fp16 on 1 x G80")
    assert abs(r["break_even_util"] - r["per_1k_full"] / (LAB["api_per_request"] * 1000)) < 1e-9


def test_showback_flags_untagged_and_anomaly_finds_the_storm():
    assert LAB["showback"]["flags"]
    assert LAB["anomaly"]["total"] == [19] and LAB["anomaly"]["by_center"]["customer-care"] == [19]


def test_report_is_deterministic():
    assert format_report(LAB) == format_report(run_lab())
