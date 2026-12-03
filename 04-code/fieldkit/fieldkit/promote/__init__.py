"""fieldkit.promote (Definitive Edition, Chapter 16): CI/CD for models and agents.

The release unit is a content-addressed bundle (code, model snapshot, prompt, tool schemas, guardrail
cards, retrieval snapshot, router thresholds, evaluation set, journal schema). The pipeline chooses its
stages from what changed, treats nondeterministic checks as rates, caches evaluation on component
digests, gates live traffic with a sequential canary that can say "hold", drills rollback against the
journal schema, enforces separation of duties and a change freeze, watches provider snapshot retirement
and alias drift, and signs a release record over a hash-chained evidence trail.

Larkspur Release Desk is a labeled synthetic lab (case LR-1608, seed 16). It reuses fieldkit.pyramid
(slice_verdict, EvidenceRecord, chain, verify), fieldkit.acceptance and the Wilson interval of
fieldkit.subeval.
"""
from __future__ import annotations

from .manifest import Bundle, KINDS, STAGE_ORDER, REQUIRED, lint as lint_bundle, diff, required_stages
from .flaky import CheckRuns, classify, single_run_block_rate, retry_until_green, masked_by_retries, rate_plan
from .cache import EvalStage, stage_cost
from .canary import SPRT, Ramp, stream, run_canary, peeking_study, outcome_study, ROLLBACK, PROMOTE, HOLD
from .rollback import Registry, InFlight, drill
from .release import lint_approvals, retirement, weekly_drift, sign, verify_signature, LAB_KEY
from .world import (SEED, CASE, DESK, NOTE, LAB_DATE, PROD, plans, SCENARIOS, EVAL_STAGES,
                    WEEKLY_PINNED, WEEKLY_ALIAS, WEEKLY_N, FREEZE)
from .pipeline import run as run_pipeline, TEST, Outcome
from ..pyramid import verify as verify_chain

PROMOTE_VERSION = "1.0"


def run_lab() -> dict:
    outs = [run_pipeline(p) for p in plans()]
    by = {o.name: o for o in outs}
    # tamper: edit the canary verdict in the rolled-back model's record after signing
    m = by["v42-model"]
    tampered = dict(m.record); tampered["decision"] = "released"
    ev = m.evidence
    import copy
    ev_mid = copy.deepcopy(ev); ev_mid[1].verdict = "pass"          # the offline record
    ev_last = copy.deepcopy(ev); ev_last[-1].verdict = "pass"       # the canary record
    head_ok_last = ev_last[-1].digest() == m.record["evidence_head"]
    # journal contract step after the expand release
    from .world import _with
    from .rollback import InFlight as IF
    expand = by["v42-expand"]
    contract_b = _with("v43-contract", code="git:8be410c", journal_schema="w3/r2,3")
    contract_drill = drill((2, 3), [IF(f"run-{i:02d}", contract_b.digest(), 3) for i in range(1, 8)],
                           contract_b.digest(), "expand")
    flaky = classify(SCENARIOS)
    gate_checks = [c for c in SCENARIOS if c.name[:2] in ("S1", "S2", "S3", "S4", "S5")]
    block = single_run_block_rate(gate_checks)
    cost = {}
    for o in outs:
        if o.decision == "refused" and o.stopped_at == "build":
            continue
        cost[o.name] = dict(cached=stage_cost(EVAL_STAGES, o.changed, True),
                            full=stage_cost(EVAL_STAGES, o.changed, False))
    peek_good = peeking_study(0.04, 0.04, 1000, 2000, 100, SEED * 1000 + 1, TEST)
    peek_bad = peeking_study(0.08, 0.04, 1000, 2000, 100, SEED * 1000 + 2, TEST)
    marginal = run_canary(stream(0.06, 1609, 6000), TEST, Ramp())
    studies = {str(r): outcome_study(r, 1000, SEED * 100 + int(r * 100), TEST) for r in (0.04, 0.06, 0.08, 0.09)}
    small = Ramp(min_labels=(50, 50, 100, 100), cap=400)
    small_budget = outcome_study(0.06, 1000, SEED * 100 + 66, TEST, small)
    return {
        "seed": SEED, "case": CASE, "desk": DESK, "note": NOTE, "version": PROMOTE_VERSION, "lab_date": LAB_DATE,
        "prod": dict(name=PROD.name, digest=PROD.short(), components=PROD.components),
        "sprt": dict(p0=TEST.p0, p1=TEST.p1, alpha=TEST.alpha, beta=TEST.beta,
                     upper=round(TEST.upper, 4), lower=round(TEST.lower, 4),
                     step_err=round(TEST.step(1), 6), step_ok=round(TEST.step(0), 6)),
        "ramp": dict(shares=Ramp().shares, min_labels=Ramp().min_labels, cap=Ramp().cap, label_rate=Ramp().label_rate),
        "releases": [dict(name=o.name, story=o.story, digest=o.digest, changed=o.changed, stages=o.stages,
                          decision=o.decision, stopped_at=o.stopped_at,
                          detail={k: v for k, v in o.detail.items() if k != "canary_path"},
                          evidence=[(r.check, r.verdict) for r in o.evidence], signature=o.signature[:16])
                     for o in outs],
        "canary_paths": {o.name: o.detail.get("canary_path") for o in outs if o.detail.get("canary_path")},
        "tamper": dict(signature_ok=verify_signature(m.record, m.signature),
                       tampered_signature_ok=verify_signature(tampered, m.signature),
                       chain_ok=verify_chain(ev) is None and ev[-1].digest() == m.record["evidence_head"],
                       records=len(ev), edit_middle_breaks_at=verify_chain(ev_mid),
                       edit_last_links_ok=verify_chain(ev_last) is None, edit_last_head_matches=head_ok_last),
        "contract_step": contract_drill,
        "flaky": flaky,
        "single_run_block_rate": round(block, 6),
        "retry3_green": round(retry_until_green(block, 3), 6),
        "s6_masked_by_3_retries": round(masked_by_retries(0.0, 3), 6),
        "s5_green_within_3": round(masked_by_retries(11 / 20, 3), 6),
        "rate_plan_5_vs_20": rate_plan(0.05, 0.20),
        "cost": cost,
        "peeking": dict(good=peek_good, bad=peek_bad),
        "marginal": dict(true_rate=0.06, seed=1609, decision=marginal.decision, labels=marginal.labels,
                         errors=marginal.errors, rate=round(marginal.rate, 6), stage_reached=marginal.stage_reached,
                         exposed_requests=marginal.exposed_requests, llr=round(marginal.llr, 4)),
        "outcome_study": studies,
        "small_budget_6pct": dict(cap=400, min_labels=(50, 50, 100, 100), **small_budget),
        "weekly_pinned": weekly_drift(WEEKLY_PINNED, WEEKLY_N),
        "weekly_alias": weekly_drift(WEEKLY_ALIAS, WEEKLY_N),
        "retirement_prod": retirement(PROD.components["model"], LAB_DATE),
        "freeze": FREEZE,
        "freeze_checks": dict(
            normal=lint_approvals("dev.a", [("eval.b", "eval-owner"), ("risk.c", "risk-owner")], ["router"], "2026-12-26"),
            emergency_ok=lint_approvals("dev.a", [("eval.b", "eval-owner"), ("risk.c", "risk-owner")], ["router"],
                                        "2026-12-26", True, "2026-12-28"),
            emergency_late=lint_approvals("dev.a", [("eval.b", "eval-owner"), ("risk.c", "risk-owner")], ["router"],
                                          "2026-12-26", True, "2027-01-05")),
    }


def format_report(lab: dict | None = None) -> str:
    lab = lab or run_lab()
    L = [f"{lab['desk']}, case {lab['case']}, seed {lab['seed']} (fieldkit.promote {lab['version']})", lab["note"], "",
         f"production {lab['prod']['name']} digest {lab['prod']['digest']}; lab date {lab['lab_date']}",
         f"SPRT p0={lab['sprt']['p0']} p1={lab['sprt']['p1']} alpha={lab['sprt']['alpha']} beta={lab['sprt']['beta']}: "
         f"rollback at LLR >= {lab['sprt']['upper']}, promote at LLR <= {lab['sprt']['lower']} after the ramp minimums",
         f"ramp shares {lab['ramp']['shares']} min labels {lab['ramp']['min_labels']} cap {lab['ramp']['cap']} "
         f"label rate {lab['ramp']['label_rate']}", "", "Releases:"]
    for r in lab["releases"]:
        L.append(f"  {r['name']:<13} {r['decision']:<11} at {r['stopped_at']:<14} changed={','.join(r['changed'])}")
        L.append(f"      stages: {' > '.join(r['stages'])}")
        d = r["detail"]
        if d.get("build"):
            for p in d["build"]:
                L.append(f"      build: {p}")
        if "offline" in d:
            bad = [x for x in d["offline"] if x["verdict"] != "pass"]
            for x in bad:
                L.append(f"      offline {x['slice']}: n={x['n']} gains={x['gains']} losses={x['losses']} "
                         f"p={x['p']:.6f} -> {x['verdict']}")
            if not bad:
                L.append("      offline: 8 of 8 slices pass")
        if "shadow" in d:
            s = d["shadow"]
            L.append(f"      shadow: {s['disagreements']}/{s['mirrored']} disagree ({s['rate']:.2%}, Wilson upper "
                     f"{s['wilson_upper']:.2%}), mirrored {s['channels']} -> {s['verdict']}")
        if "rollback_drill" in d:
            x = d["rollback_drill"]
            L.append(f"      rollback drill: in-flight {x['inflight_on_candidate']}, resumed by previous "
                     f"{x['resumed_by_previous']}, unreadable {len(x['unreadable_by_previous'])} -> "
                     f"{'safe' if x['safe'] else 'UNSAFE'}")
        if d.get("approvals"):
            for p in d["approvals"]:
                L.append(f"      approvals: {p}")
        if "rebaseline" in d:
            x = d["rebaseline"]
            L.append(f"      rebaseline: incumbent {x['old'][0]}/{x['old'][1]} ({x['old_rate']:.2%}) on v5 -> "
                     f"{x['new'][0]}/{x['new'][1]} ({x['new_rate']:.2%}) on v6")
        if "canary" in d:
            c = d["canary"]
            L.append(f"      canary: true {c['true_rate']:.0%} seed {c['seed']} -> {c['decision']} after {c['labels']} "
                     f"labels ({c['errors']} errors, {c['rate']:.2%}, Wilson {c['wilson'][0]:.2%}-{c['wilson'][1]:.2%}), "
                     f"stage {c['stage_reached']:.0%}, ~{c['exposed_requests']} requests exposed")
        if "live_after" in d:
            L.append(f"      live after rollback: {d['live_after']} (production v41)")
    t = lab["tamper"]
    L += ["", f"signed record verifies: {t['signature_ok']}; after editing the decision: {t['tampered_signature_ok']}",
          f"evidence chain intact: {t['chain_ok']} ({t['records']} records); editing the offline record breaks the "
          f"chain at record {t['edit_middle_breaks_at']}; editing the last (canary) record leaves the links intact="
          f"{t['edit_last_links_ok']} but its digest matches the signed head={t['edit_last_head_matches']}",
          f"journal contract step (w3, previous reads 2 and 3): resumed {lab['contract_step']['resumed_by_previous']} "
          f"of {lab['contract_step']['inflight_on_candidate']}, safe={lab['contract_step']['safe']}", "",
          "Scenario reruns (20 each):"]
    for k, v in lab["flaky"].items():
        L.append(f"  {k:<30} {v['passes']:>2}/{v['runs']} {v['status']:<12} Wilson {v['wilson'][0]:.1%}-{v['wilson'][1]:.1%}"
                 f"  failure upper95 {v['failure_upper95']:.1%}")
    rp = lab["rate_plan_5_vs_20"]
    L += [f"no-op change blocked by a single-run gate on S1-S5: {lab['single_run_block_rate']:.1%}; "
          f"green within 3 retries: {lab['retry3_green']:.1%}",
          f"S5 (11/20) shows green at least once in 3 retries: {lab['s5_green_within_3']:.1%}; "
          f"S6 (0/20) never does: {lab['s6_masked_by_3_retries']:.1%}",
          f"rate plan, 5% against 20% failure: n={rp['n']}, at most {rp['c']} failures; "
          f"zero-failure demonstration of 5%: {rp['zero_failure_n']} reruns", "", "Evaluation cost per release (stand-in $):"]
    for k, v in lab["cost"].items():
        L.append(f"  {k:<13} cached ${v['cached']['cost']:.2f} {v['cached']['minutes']:.0f} min; "
                 f"uncached ${v['full']['cost']:.2f} {v['full']['minutes']:.0f} min")
    pg, pb = lab["peeking"]["good"], lab["peeking"]["bad"]
    L += ["", f"Peeking study ({pg['sims']} canaries of {pg['n']} labels, look every {pg['every']}):",
          f"  true 4% (no regression): naive peek rolls back {pg['naive_peek']:.1%}, one look at the end "
          f"{pg['fixed_end']:.1%}, SPRT {pg['sprt']:.1%}",
          f"  true 8% (regression):    naive peek {pb['naive_peek']:.1%}, one look at the end {pb['fixed_end']:.1%}, "
          f"SPRT {pb['sprt']:.1%}"]
    mg = lab["marginal"]
    L.append("staged canary decisions over 1000 seeded streams each:")
    for k, v in lab["outcome_study"].items():
        L.append(f"  true {float(k):.0%}: rollback {v['rollback']:.1%}, promote {v['promote']:.1%}, hold {v['hold']:.1%}, "
                 f"mean labels {v['mean_labels']}")
    sb = lab["small_budget_6pct"]
    L.append(f"  true 6%, label cap 400, minimums {sb['min_labels']}: rollback {sb['rollback']:.1%}, promote "
             f"{sb['promote']:.1%}, hold {sb['hold']:.1%}")
    L += [f"marginal candidate, true 6% seed 1609: {mg['decision']} after {mg['labels']} labels ({mg['errors']} errors, "
          f"{mg['rate']:.2%}), stage {mg['stage_reached']:.0%}, LLR {mg['llr']}", "",
          "Weekly re-score of production on the frozen gold-300 set:"]
    L.append("  pinned: " + " ".join(f"w{w['week']}:{w['errors']}{'!' if w['alarm'] else ''}" for w in lab["weekly_pinned"]))
    L.append("  alias:  " + " ".join(f"w{w['week']}:{w['errors']}{'!' if w['alarm'] else ''}" for w in lab["weekly_alias"]))
    rt = lab["retirement_prod"]
    L += [f"production snapshot {rt['model']} retires {rt['retires']}: {rt['days_left']} days from the lab date; "
          f"requalify={rt['requalify']}",
          f"freeze {lab['freeze'][0]} to {lab['freeze'][1]}: normal release on 2026-12-26 -> {lab['freeze_checks']['normal']}",
          f"  emergency with review due 2026-12-28 -> {lab['freeze_checks']['emergency_ok'] or 'allowed'}",
          f"  emergency with review due 2027-01-05 -> {lab['freeze_checks']['emergency_late']}"]
    return "\n".join(L) + "\n"
