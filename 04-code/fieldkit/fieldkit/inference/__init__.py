"""fieldkit.inference (Definitive Edition, Chapter 17): private inference and inference economics.

Memory arithmetic for weights and the KV cache (grouped-query attention, quantized weights, paged blocks
against max-context reservation); a step-time model and a continuous-batching simulator that finds the
highest arrival rate one replica can serve inside a latency SLO and checks Little's law on the result;
capacity plans for a lost replica and a lost zone; a route lint for a residency boundary with cold start
and detection time; a paired, per-slice quality gate that treats a quantized build as a model change; and
unit economics: cost per 1,000 requests at a utilization, break-even utilization against a per-token
endpoint, monthly TCO with ownership, scheduled scaling, a commitment plan, showback by cost-center tag
and a spend anomaly check.

Tamarack Inference Desk is a labeled synthetic lab (case TI-1709, seed 17). It reuses fieldkit.finetune
(PairedComparison, wilson, ServingOption, crossover).
"""
from __future__ import annotations
import math
from .world import (SEED, CASE, DESK, NOTE, SHAPES, CARDS, SLO, HOURLY, CLASS_SHARE, CLASSES, HOME_REGION,
                    BUSINESS_DAYS, MAX_CONTEXT, GB)
from .memory import weight_bytes, kv_bytes_per_token, fit, lint_plan, lengths, paged_vs_reserved
from .serving import Engine, arrivals, simulate, meets, max_rate, pct
from .routing import Endpoint, RouteTable, lint_routes, cold_start_s, detection_s, plan, LOAD_GBS, WARMUP_S
from .quality import gate, compare, CELLS, SLICES, MAX_POINT_LOSS
from . import economics as econ
from ..finetune import ServingOption, crossover

INFERENCE_VERSION = "1.0"
SIM_SECONDS = 600.0
CONFIGS = [("T-8B", "G80", "fp16", 1), ("T-8B", "G80", "int8", 1), ("T-8B", "G80", "int4", 1),
           ("T-8B", "G48", "fp16", 1), ("T-8B", "G48", "int8", 1), ("T-8B", "G24", "int8", 1),
           ("T-70B", "G80", "int8", 2), ("T-70B", "G80", "fp16", 4)]
FITS = [("T-8B", "G24", "fp16", 1), ("T-8B", "G24", "int8", 1), ("T-8B", "G24", "int4", 1),
        ("T-8B", "G80", "fp16", 1), ("T-8B-mha", "G80", "fp16", 1), ("T-70B", "G80", "fp16", 1),
        ("T-70B", "G80", "fp16", 2), ("T-70B", "G80", "fp16", 4), ("T-70B", "G80", "int8", 2),
        ("T-70B", "G80", "int4", 1)]


def _eng(m, c, f, n):
    return Engine(SHAPES[m], CARDS[c], f, n)


def route_tables(digest: str):
    eps = {
        "tam-a1": Endpoint("tam-a1", "region-1", "a", "private", digest),
        "tam-b1": Endpoint("tam-b1", "region-1", "b", "private", digest),
        "tam-dr": Endpoint("tam-dr", "region-2", "a", "private", digest),
        "vendor": Endpoint("vendor", "region-1", "-", "external", "vendor/hosted-m-2026-10", evaluated=False),
    }
    draft = RouteTable(eps, {"public": ["tam-a1", "vendor"], "internal": ["tam-a1", "tam-dr"],
                             "restricted": ["tam-a1", "vendor"]},
                       allowed_regions={"public": {"region-1", "region-2"}, "internal": {"region-1", "region-2"},
                                        "restricted": {"region-1"}},
                       allow_external={"public": True}, health={"interval_s": 10, "fail_after": 3})
    revised = RouteTable(eps, {"public": ["tam-a1", "tam-b1", "tam-dr"], "internal": ["tam-a1", "tam-b1", "tam-dr"],
                               "restricted": ["tam-a1", "tam-b1"]},
                         allowed_regions=draft.allowed_regions, allow_external={"public": True},
                         health={"interval_s": 5, "fail_after": 2, "breaker_open_s": 30})
    return draft, revised


def run_lab() -> dict:
    lab = {"seed": SEED, "case": CASE, "desk": DESK, "note": NOTE, "version": INFERENCE_VERSION, "slo": SLO}
    # --- memory
    lab["fits"] = [fit(SHAPES[m], CARDS[c], f, n_cards=n) for m, c, f, n in FITS]
    lab["kv_per_token_kib"] = {k: kv_bytes_per_token(s) / 1024 for k, s in SHAPES.items()}
    sample = lengths(4000, SEED)
    mean_p = sum(p for p, o in sample) / len(sample); mean_o = sum(o for p, o in sample) / len(sample)
    lab["mean_tokens"] = {"prompt": mean_p, "output": mean_o}
    prompts = [p for p, o in sample]
    lab["prompt_p95"] = pct(prompts, 0.95); lab["prompt_clipped"] = sum(1 for p in prompts if p >= 7000)
    lab["paged"] = paged_vs_reserved(SHAPES["T-8B"], CARDS["G80"], "fp16", 1, sample)
    lab["plan_lints"] = {
        "T-70B fp16 on 2 x G80, 20 sequences": lint_plan(SHAPES["T-70B"], CARDS["G80"], "fp16", 2, 20, mean_p + mean_o),
        "T-8B fp16 on 1 x G24, 20 sequences": lint_plan(SHAPES["T-8B"], CARDS["G24"], "fp16", 1, 20, mean_p + mean_o),
        "T-8B int8 on 1 x G80, 64 sequences": lint_plan(SHAPES["T-8B"], CARDS["G80"], "int8", 1, 64, mean_p + mean_o),
    }
    # --- step time and batching
    e = _eng("T-8B", "G80", "fp16", 1)
    lab["steps"] = [{"batch": b, "step_ms": e.decode_step(b, b * (mean_p + mean_o / 2)) * 1000,
                     "tok_s": b / e.decode_step(b, b * (mean_p + mean_o / 2))} for b in (1, 8, 32, 64, 128)]
    lab["prefill_ms_median_prompt"] = e.prefill(2000) * 1000
    lab["prefill_s_long"] = {"T-8B int8 on 1 x G24, p95 prompt": _eng("T-8B", "G24", "int8", 1).prefill(lab["prompt_p95"]),
                             "T-8B int8 on 1 x G24, 7,000-token prompt": _eng("T-8B", "G24", "int8", 1).prefill(7000),
                             "T-70B int8 on 2 x G80, p95 prompt": _eng("T-70B", "G80", "int8", 2).prefill(lab["prompt_p95"])}
    lab["batch_caps"] = {b: max_rate(e, b, SLO, SEED, SIM_SECONDS)[0] for b in (8, 16, 32, 64, 128)}
    lab["little"] = []
    for lam in (1.0, 2.0, 2.5, 3.5):
        r = simulate(e, arrivals(lam, SIM_SECONDS, SEED), 64, SIM_SECONDS)
        lab["little"].append({"rate": lam, "L_obs": r["little_L_observed"], "lambdaW": r["little_lambda_W"],
                              "W": r["W"], "ttft_p95": r["ttft_p95"], "tpot_p95": r["tpot_p95"], "ok": meets(r, SLO)})
    # --- quality gate for quantized builds
    lab["quality"] = {f: gate(f) for f in ("int8", "int4")}
    eligible_fmt = {"fp16"} | {f for f, g in lab["quality"].items() if g["passed"]}
    # --- configs at the SLO, cost per 1k at full and planned utilization
    api_req = econ.api_cost_per_request(mean_p, mean_o)
    lab["api_per_request"] = api_req
    rows = []
    for m, c, f, n in CONFIGS:
        eng = _eng(m, c, f, n)
        rate, res = max_rate(eng, 64, SLO, SEED, SIM_SECONDS)
        price = CARDS[c].price_hour * n
        rows.append({"cfg": f"{m} {f} on {n} x {c}", "model": m, "card": c, "fmt": f, "n_cards": n, "rate": rate,
                     "price_hour": price,
                     "per_1k_full": econ.cost_per_1k(price, rate, 1.0) if rate else None,
                     "break_even_util": econ.break_even_utilization(price, rate, api_req) if rate else None,
                     "eligible": m == "T-8B" and f in eligible_fmt,
                     "ttft_p95": res["ttft_p95"] if res else None, "tpot_p95": res["tpot_p95"] if res else None})
    lab["configs"] = rows
    # error rate on the expert set by format (fp16 is the baseline arm of both comparisons)
    q = {f: compare(f)["overall"] for f in ("int8", "int4")}
    err = {"fp16": 1 - q["int8"].right_a / q["int8"].n, "int8": 1 - q["int8"].right_b / q["int8"].n,
           "int4": 1 - q["int4"].right_b / q["int4"].n}
    lab["error_rate"] = err
    vol = econ.monthly_requests()
    lab["volume"] = vol
    def zs_plan_cost(r):
        nz = [max(2, 2 * math.ceil(h / 3600 / r["rate"] - 1e-9)) for h in HOURLY]
        return econ.commit_plan(nz, 2, r["price_hour"])["best_cost"]
    sel = []
    for r in rows:
        if not (r["eligible"] and r["rate"]):
            continue
        comp = zs_plan_cost(r)
        rework = vol * (err[r["fmt"]] - err["fp16"]) * econ.REWORK
        sel.append({"cfg": r["cfg"], "compute": comp, "rework_vs_fp16": rework, "total": comp + rework})
    lab["selection"] = sel
    best_name = min(sel, key=lambda x: x["total"])["cfg"]
    best = next(r for r in rows if r["cfg"] == best_name)
    lab["chosen"] = best["cfg"]
    f16 = next(x for x in sel if x["cfg"] == "T-8B fp16 on 1 x G80")
    i8 = next(x for x in sel if x["cfg"] == "T-8B int8 on 1 x G80")
    saving = f16["compute"] - i8["compute"]
    lab["quant_decision"] = {"compute_saving": saving, "rework_at_point": i8["rework_vs_fp16"],
                             "rework_at_limit": vol * MAX_POINT_LOSS / 100 * econ.REWORK,
                             "break_even_points": 100 * saving / (vol * econ.REWORK) if saving > 0 else 0.0}
    # --- capacity and failover
    peak = max(HOURLY) / 3600
    cap = plan(peak, best["rate"])
    lab["capacity"] = cap
    eng = _eng(best["model"], best["card"], best["fmt"], best["n_cards"])
    def run(rate, seed):
        rs = [simulate(eng, arrivals(rate, SIM_SECONDS, seed + k), 64, SIM_SECONDS) for k in range(3)]
        w = max(rs, key=lambda r: r["ttft_p95"])
        return {"rate": rate, "ttft_p95": w["ttft_p95"], "tpot_p95": max(r["tpot_p95"] for r in rs),
                "ok": all(meets(r, SLO) for r in rs), "W": sum(r["W"] for r in rs) / 3}
    n = cap["n"]
    lab["failover"] = {
        "normal": run(peak / n, SEED + 10),
        "n_lose_one": run(peak / (n - 1), SEED + 20) if n > 1 else None,
        "n_plus_1_lose_one": run(peak / n, SEED + 30),
        "n_plus_1_lose_zone": run(peak / ((n + 1) // 2), SEED + 40),
        "zone_safe_lose_zone": run(peak / n, SEED + 50),
    }
    lab["failover_seeds"] = "three streams each, seeds 27-29, 37-39, 47-49, 57-59, 67-69"
    W = lab["failover"]["normal"]["W"]
    lab["inflight_lost_per_replica"] = (peak / n) * W
    wb = weight_bytes(SHAPES[best["model"]], best["fmt"])
    _, revised = route_tables("sha256:5d1e")
    lab["cold_start"] = {"chosen": cold_start_s(wb), "T-8B fp16": cold_start_s(weight_bytes(SHAPES["T-8B"], "fp16")),
                         "T-70B fp16": cold_start_s(weight_bytes(SHAPES["T-70B"], "fp16")),
                         "detect_draft": detection_s({"interval_s": 10, "fail_after": 3}),
                         "detect_revised": detection_s(revised.health)}
    draft, revised = route_tables("sha256:5d1e")
    lab["routes"] = {"draft": lint_routes(draft, "sha256:5d1e"), "revised": lint_routes(revised, "sha256:5d1e"),
                     "revised_table": revised.routes}
    # restricted traffic must survive a zone loss inside region-1
    rpeak = peak * CLASS_SHARE["restricted"]
    lab["restricted"] = {"peak": rpeak, "n": math.ceil(rpeak / best["rate"] - 1e-9),
                         "zone_safe": 2 * math.ceil(rpeak / best["rate"] - 1e-9)}
    # --- economics
    price = best["price_hour"]
    need = econ.hourly_need(best["rate"], floor=2, spare=1)
    need_zs = [max(2, 2 * math.ceil(h / 3600 / best["rate"] - 1e-9)) for h in HOURLY]
    api_all = vol * api_req
    cp = econ.commit_plan(need, 2, price)
    cpz = econ.commit_plan(need_zs, 2, price)
    m = {"per-token endpoint for everything (refused: restricted)": (api_all, False),
         f"always-on zone-safe ({cap['zone_safe']})": (econ.always_on(cap["zone_safe"], price), True),
         f"always-on N+1 ({cap['n_plus_1']})": (econ.always_on(cap["n_plus_1"], price), False),
         "scheduled N+1 (need + 1, floor 2)": (econ.scheduled(need, 2, price), False),
         "scheduled N+1 + commitment": (cp["best_cost"], False),
         "scheduled zone-safe (2 x need, floor 2)": (econ.scheduled(need_zs, 2, price), True),
         "scheduled zone-safe + commitment": (cpz["best_cost"], True)}
    own = econ.ownership()
    lab["monthly"] = {k: {"compute": v, "zone_safe": z, "ownership": 0.0 if k.startswith("per-token") else own,
                          "total": v + (0.0 if k.startswith("per-token") else own)} for k, (v, z) in m.items()}
    lab["need_zone_safe"] = need_zs
    lab["commit_zone_safe"] = {"best_k": cpz["best_k"], "best_cost": cpz["best_cost"], "on_demand": cpz["on_demand"],
                               "busy_share": cpz["busy_share"]}
    lab["need"] = need
    lab["commit"] = {"best_k": cp["best_k"], "best_cost": cp["best_cost"], "on_demand": cp["on_demand"],
                     "busy_share": cp["busy_share"]}
    # split: restricted private (zone-safe floor), the rest to the in-region per-token endpoint
    rneed = [max(2, 2 * math.ceil(h * CLASS_SHARE["restricted"] / 3600 / best["rate"] - 1e-9)) for h in HOURLY]
    rcp = econ.commit_plan(rneed, 2, price)
    split_private = rcp["best_cost"] + own
    split_api = vol * (1 - CLASS_SHARE["restricted"]) * api_req
    lab["split"] = {"private": split_private, "api": split_api, "total": split_private + split_api,
                    "restricted_per_1k": split_private / (vol * CLASS_SHARE["restricted"]) * 1000,
                    "api_per_1k": api_req * 1000, "need": rneed}
    allp = lab["monthly"]["scheduled zone-safe + commitment"]["total"]
    lab["blended_per_request"] = allp / vol
    api = ServingOption("per-token endpoint", api_req)
    lab["crossover_requests"] = {
        k: crossover(api, ServingOption(k, 0.0, lab["monthly"][k]["compute"], own))
        for k in (f"always-on N+1 ({cap['n_plus_1']})", f"always-on zone-safe ({cap['zone_safe']})",
                  "scheduled zone-safe + commitment")}
    # utilization actually achieved by the plan
    served = sum(HOURLY) * BUSINESS_DAYS + (vol - sum(HOURLY) * BUSINESS_DAYS)
    rh = sum(econ.replica_hours_profile(need_zs, 2))
    lab["utilization"] = served / (rh * best["rate"] * 3600)
    per_req = {r["fmt"]: r["per_1k_full"] / 1000 for r in rows if r["model"] == "T-8B" and r["card"] == "G80"}
    lab["cost_per_correct"] = {f: {"error": err[f], "per_request": per_req[f],
                                   "per_correct": econ.cost_per_correct(per_req[f], err[f])} for f in ("fp16", "int8", "int4")}
    lab["showback"] = econ.showback(vol, lab["blended_per_request"])
    series = econ.daily_series(SEED)
    lab["anomaly"] = {"total": econ.anomalies(series, "total"),
                      "by_center": {k: econ.anomalies(series, k) for k in econ.TAGS},
                      "storm_day_total": next(s["total"] for s in series if s["day"] == 19),
                      "median_weekday_total": sorted(s["total"] for s in series if s["day"] % 7 not in (6, 0))[10]}
    return lab


def _f(x, d=2):
    return "n/a" if x is None else f"{x:,.{d}f}"


def format_report(lab: dict | None = None) -> str:
    lab = lab or run_lab()
    L = [f"{lab['desk']}, case {lab['case']}, seed {lab['seed']} (fieldkit.inference {lab['version']})", lab["note"],
         f"SLO: time to first token p95 <= {lab['slo']['ttft_p95_s']} s; time per output token p95 <= "
         f"{lab['slo']['tpot_p95_s'] * 1000:.0f} ms", "",
         "1. Memory: weights + KV cache (max context 8,192 reserved per sequence)"]
    for r in lab["fits"]:
        L.append(f"  {r['model']:<9}{r['fmt']:<5} on {r['n_cards']} x {r['card']}: weights {r['weights_gb']:>6.2f} GB, "
                 f"free {r['free_gb']:>7.2f} GB, KV {r['kv_per_token_kib']:.0f} KiB/token -> "
                 f"{r['seqs']} sequences{'' if r['fits'] else '  (does not fit)'}")
    mt = lab["mean_tokens"]; pg = lab["paged"]
    L.append(f"  mean prompt {mt['prompt']:,.0f} tokens, mean output {mt['output']:,.0f} tokens (4,000 seeded requests)")
    L.append(f"  95th-percentile prompt {lab['prompt_p95']:,.0f} tokens; {lab['prompt_clipped']} prompts clipped at 7,000 tokens")
    L.append(f"  T-8B fp16 on 1 x G80: reserved-max {pg['reserved']} sequences (waste {pg['reserved_waste']:.1%}), "
             f"paged {pg['paged']} ({pg['ratio']}x; fragmentation {pg['paged_fragmentation']:.2%})")
    for k, v in lab["plan_lints"].items():
        L.append(f"  plan lint {k}: {'; '.join(v) if v else 'ok'}")
    L += ["", "2. Batching on T-8B fp16, 1 x G80 (step-time model)"]
    for s in lab["steps"]:
        L.append(f"  batch {s['batch']:>3}: decode step {s['step_ms']:5.1f} ms, {s['tok_s']:6,.0f} output tokens/s")
    L.append(f"  prefill of a 2,000-token prompt: {lab['prefill_ms_median_prompt']:.0f} ms")
    L.append("  prefill of long prompts: " + "; ".join(f"{k} {v:.2f} s" for k, v in lab["prefill_s_long"].items()))
    L.append("  highest rate meeting the SLO by batch cap: " +
             ", ".join(f"{b}: {r:.2f} req/s" for b, r in lab["batch_caps"].items()))
    L.append("  Little's law (batch cap 64): rate, observed L, lambda x W, W, p95 TTFT, p95 TPOT, SLO")
    for x in lab["little"]:
        L.append(f"    {x['rate']:.2f} req/s  L={x['L_obs']:6.1f}  lambdaW={x['lambdaW']:6.1f}  W={x['W']:6.1f} s  "
                 f"{x['ttft_p95']:6.2f} s  {x['tpot_p95'] * 1000:5.1f} ms  {'meets' if x['ok'] else 'misses'}")
    L += ["", "3. Quantized builds are model changes (paired, per slice, 600 expert documents)"]
    for f, g in lab["quality"].items():
        L.append(f"  {f}: {'PASS' if g['passed'] else 'FAIL'}; overall {g['point_loss']:.2f} points below fp16")
        for s, r in g["rows"].items():
            L.append(f"    {s:<8} n={r['n']:<4} fp16 {r['fp16']:<4} {f} {r['cand']:<4} discordant {r['a_only']}/{r['b_only']} "
                     f"p={r['p']:.4f} {r['verdict']}")
        for x in g["fails"]:
            L.append(f"    fail: {x}")
    L += ["", f"4. Configurations at the SLO (batch cap 64); per-token endpoint ${lab['api_per_request'] * 1000:.2f} per 1,000 requests"]
    for r in lab["configs"]:
        if r["rate"]:
            L.append(f"  {r['cfg']:<26} max {r['rate']:.2f} req/s  ${r['price_hour']:.2f}/h  "
                     f"${r['per_1k_full']:.3f}/1k at full use  break-even use "
                     f"{(format(r['break_even_util'], '.0%')) if r['break_even_util'] <= 1 else 'never (over 100%)'}"
                     f"{'' if r['eligible'] else '  (not eligible)'}")
        else:
            L.append(f"  {r['cfg']:<26} misses the SLO at 0.25 req/s, the lowest rate tried  ${r['price_hour']:.2f}/h"
                     f"{'' if r['eligible'] else '  (not eligible)'}")
    L.append("  selection (zone-safe schedule + commitment; rework of extra errors against fp16 at $2.10 each):")
    for x in lab["selection"]:
        L.append(f"    {x['cfg']:<26} compute ${x['compute']:>7,.0f}  extra rework ${x['rework_vs_fp16']:>7,.0f}  "
                 f"total ${x['total']:>7,.0f}")
    qd = lab["quant_decision"]
    L.append(f"  int8 against fp16 on G80: compute saving ${qd['compute_saving']:,.0f}/month; rework if the 0.33-point "
             f"point estimate is real ${qd['rework_at_point']:,.0f}/month; at the gate's 1.0-point limit "
             f"${qd['rework_at_limit']:,.0f}/month; break-even loss {qd['break_even_points']:.3f} points")
    L.append(f"  chosen: {lab['chosen']}")
    c = lab["capacity"]; fo = lab["failover"]
    L += ["", f"5. Capacity and failover: peak {c['peak_rate']:.2f} req/s, {c['per_replica']:.2f} per replica -> "
              f"N={c['n']}, N+1={c['n_plus_1']}, zone-safe={c['zone_safe']}"]
    for k, v in fo.items():
        if v:
            L.append(f"  {k:<20} {v['rate']:.2f} req/s per replica, worst of 3 streams: p95 TTFT {v['ttft_p95']:7.2f} s, "
                     f"p95 TPOT {v['tpot_p95'] * 1000:5.1f} ms -> {'meets' if v['ok'] else 'misses'}")
    L.append(f"  in flight per replica at peak (Little: lambda x W): {lab['inflight_lost_per_replica']:.0f} requests")
    cs = lab["cold_start"]
    L.append(f"  cold start: chosen {cs['chosen']:.0f} s, T-8B fp16 {cs['T-8B fp16']:.0f} s, T-70B fp16 {cs['T-70B fp16']:.0f} s "
             f"(load {LOAD_GBS} GB/s + {WARMUP_S:.0f} s warm-up); detection draft {cs['detect_draft']:.0f} s, revised {cs['detect_revised']:.0f} s")
    L.append("  route lint, draft:")
    for p in lab["routes"]["draft"]:
        L.append(f"    {p}")
    L.append(f"  route lint, revised: {'ok' if not lab['routes']['revised'] else lab['routes']['revised']}")
    r = lab["restricted"]
    L.append(f"  restricted peak {r['peak']:.2f} req/s -> {r['n']} replicas in region-1, {r['zone_safe']} to survive a zone")
    L += ["", f"6. Monthly economics at {lab['volume']:,.0f} requests (stand-in prices; ownership ${econ.ownership():,.0f}/month)"]
    for k, v in lab["monthly"].items():
        L.append(f"  {k:<56} compute ${v['compute']:>7,.0f}  total ${v['total']:>7,.0f}  "
                 f"{'survives a zone' if v['zone_safe'] else 'not zone-safe'}")
    cm = lab["commit_zone_safe"]
    L.append(f"  zone-safe hourly need (business day): {lab['need_zone_safe']}")
    L.append(f"  commitment on the zone-safe schedule: best {cm['best_k']} committed replicas (on-demand only "
             f"${cm['on_demand']:,.0f}, with commitment ${cm['best_cost']:,.0f}); share of the month replica k runs: " +
             ", ".join(f"{k}: {v:.0%}" for k, v in cm["busy_share"].items()))
    s = lab["split"]
    L.append(f"  split: restricted private ${s['private']:,.0f} + others per-token ${s['api']:,.0f} = ${s['total']:,.0f}; "
             f"restricted ${s['restricted_per_1k']:.2f}/1k against ${s['api_per_1k']:.2f}/1k per-token")
    L.append(f"  utilization achieved by the zone-safe scheduled plan: {lab['utilization']:.0%}; blended "
             f"${lab['blended_per_request'] * 1000:.2f}/1k")
    for k, v in lab["crossover_requests"].items():
        L.append(f"  crossover with per-token, {k}: {_f(v, 0)} requests/month")
    for f, v in lab["cost_per_correct"].items():
        L.append(f"  {f}: error {v['error']:.2%}, ${v['per_request'] * 1000:.3f}/1k requests, "
                 f"${v['per_correct'] * 1000:.2f} per 1k correct documents incl. rework")
    sb = lab["showback"]
    L.append("  showback: " + ", ".join(f"{k} {n / 1e6:.2f}M ${d:,.0f}" for k, (n, d) in sb["rows"].items()))
    for x in sb["flags"]:
        L.append(f"    flag: {x}")
    an = lab["anomaly"]
    L.append(f"  anomaly check: total flags days {an['total']}; by center " +
             ", ".join(f"{k} {v}" for k, v in an["by_center"].items() if v) +
             f"; day 19 total {an['storm_day_total']:,.0f} vs weekday median {an['median_weekday_total']:,.0f}")
    return "\n".join(L) + "\n"
