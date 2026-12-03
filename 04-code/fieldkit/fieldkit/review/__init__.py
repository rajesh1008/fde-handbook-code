"""fieldkit.review (Definitive Edition, Chapter 18): human-centered review of AI decisions.

An oversight register and its lint (in-the-loop, on-the-loop, in-command; override authority, a stop and a
safe state, sampling, two-person confirmation); reviewer workload as a queue (Erlang C staffing by hour with a
utilization ceiling and shrinkage, square-root staffing, and a lognormal-handle-time simulation that checks
the formula); NASA-TLX scoring; catch trials and a stand-in vigilance decrement by time on task; three review
designs compared on designed counts (unassisted, AI draft first, decide first) with overreliance,
underreliance and exact tests; an override audit with Cohen's kappa against a blind second review, dwell
floors and override-rate bands; trust calibration by confidence band; an automated WCAG 2.2 check of a review
screen (contrast from relative luminance, target size, keyboard, focus, color alone, time limits, redundant
entry, status messages) with the manual checks it cannot do; unassisted proficiency checks with Wilson
intervals and a takeover drill; adoption read with its counter-metrics; and a lint for the human review plan.

Kestrel Review Desk is a labeled synthetic lab (case KR-1810, seed 18).
"""
from __future__ import annotations
import math
from .world import (SEED, CASE, DESK, NOTE, LABELS, HOURS, HOURLY, HANDLE, MIX, MEAN_HANDLE_MIN, HANDLE_BY_ARM,
                    WAIT_T_MIN, WAIT_TARGET, MAX_UTIL, SHRINKAGE, REVIEWERS)
from . import oversight, queueing, vigilance, reliance, audit, a11y, competence, adoption, plan
from .queueing import erlang_c, p_wait_gt, mean_wait, staff, sqrt_staffing, scheduled, hourly_plan
from .vigilance import tlx_raw, tlx_weighted, tally_from_pairs, wilson, p_detect, catch_trials, catch_trials_needed
from .reliance import fisher_two_sided
from .audit import kappa
from .a11y import luminance, contrast

REVIEW_VERSION = "1.0"
WORK_DAYS = 21
TLX_EXAMPLE = dict(mental=70, physical=10, temporal=65, performance=35, effort=60, frustration=45)
PAIRS_EXAMPLE = [("mental", "physical", "mental"), ("mental", "temporal", "mental"), ("mental", "performance", "mental"),
                 ("mental", "effort", "mental"), ("mental", "frustration", "mental"), ("physical", "temporal", "temporal"),
                 ("physical", "performance", "performance"), ("physical", "effort", "effort"),
                 ("physical", "frustration", "frustration"), ("temporal", "performance", "temporal"),
                 ("temporal", "effort", "temporal"), ("temporal", "frustration", "temporal"),
                 ("performance", "effort", "effort"), ("performance", "frustration", "performance"),
                 ("effort", "frustration", "effort")]


LOW_BAND_SHARE = sum(audit.BAND_SHARE[:2])          # bands below 0.85 confidence
HANDLES = {**HANDLE_BY_ARM, "banded": LOW_BAND_SHARE * HANDLE_BY_ARM["decide-first"] + (1 - LOW_BAND_SHARE) * HANDLE_BY_ARM["ai-first"]}


def _scaled(handle_min):
    f = handle_min / MEAN_HANDLE_MIN
    return queueing.handle_sampler({k: v * f for k, v in HANDLE.items()}, MIX)


def run_lab() -> dict:
    lab = dict(seed=SEED, case=CASE, desk=DESK, note=NOTE)
    # 18.1 oversight register
    d, r = oversight.draft_register(), oversight.revised_register()
    lab["register"] = dict(draft=oversight.lint(d), revised=oversight.lint(r), n=len(d))
    # 18.2 workload as a queue
    plans = {arm: hourly_plan(HOURLY, h, WAIT_T_MIN, WAIT_TARGET, MAX_UTIL, SHRINKAGE) for arm, h in HANDLES.items()}
    lab["plans"] = plans
    avg = sum(HOURLY) / len(HOURLY)
    mu = 1 / MEAN_HANDLE_MIN
    flat = staff(avg / 60, mu, WAIT_T_MIN, WAIT_TARGET, MAX_UTIL)
    by_hour = [p["c"] for p in plans["ai-first"]]
    sims = {}
    for name, st, h in (("by hour (Erlang C)", by_hour, "ai-first"), ("flat at the daily average", [flat] * len(HOURLY), "ai-first"),
                        ("flat at the peak", [max(by_hour)] * len(HOURLY), "ai-first"),
                        ("by hour, decide-first staffing", [p["c"] for p in plans["decide-first"]], "decide-first"),
                        ("by hour, banded staffing", [p["c"] for p in plans["banded"]], "banded"),
                        ("AI outage on ai-first staffing", by_hour, "unassisted")):
        s = queueing.summarize(queueing.simulate(HOURLY, st, _scaled(HANDLES[h]), SEED), WAIT_T_MIN)
        sims[name] = dict(staffing=st, reviewer_hours=sum(st), p_gt_t=s["p_gt_t"], p90=s["p90"], mean=s["mean"],
                          util=s["util"], n=s["n"], by_hour=[x["p_gt_t"] for x in s["rows"]])
    lab["sims"] = sims
    lab["flat"] = flat
    # a specialist pool for complex disputes against one pooled desk, at the peak hour
    pk = max(HOURLY)
    split = {}
    for kind in HANDLE:
        lam_k = pk * MIX[kind] / 60
        split[kind] = staff(lam_k, 1 / HANDLE[kind], WAIT_T_MIN, WAIT_TARGET, MAX_UTIL)
    lab["split_peak"] = dict(pooled=plans["ai-first"][HOURLY.index(pk)]["c"], split=split, total=sum(split.values()))
    lab["sqrt"] = {beta: [sqrt_staffing(n / 60 * MEAN_HANDLE_MIN, beta) for n in HOURLY] for beta in (0.5, 1.0, 1.5)}
    lab["daily"] = sum(HOURLY)
    # 18.3 workload, fatigue, vigilance
    lab["tlx"] = dict(raw=tlx_raw(TLX_EXAMPLE), tally=tally_from_pairs(PAIRS_EXAMPLE))
    lab["tlx"]["weighted"] = tlx_weighted(TLX_EXAMPLE, lab["tlx"]["tally"])
    lab["vigilance"] = {k: catch_trials(k, SEED) for k in ("unbroken", "breaks-50-10")}
    lab["catch_needed"] = {hw: catch_trials_needed(0.85, hw) for hw in (0.10, 0.05, 0.03)}
    lab["p_detect"] = {m: p_detect(m) for m in (0, 30, 60, 120, 240)}
    # 18.4 reliance designs
    lab["reliance"] = reliance.compare()
    monthly = sum(HOURLY) * WORK_DAYS
    lab["monthly"] = monthly
    lab["errors"] = {a: reliance.errors_per_month(a, monthly) for a in reliance.DESIGN}
    ar, df = lab["reliance"]["arms"]["ai-first"], lab["reliance"]["arms"]["decide-first"]
    n_over = reliance.n_two_proportions(ar["overreliance"], df["overreliance"])
    lab["study_size"] = dict(overreliance_wrong_cases=n_over,
                             overreliance_disputes=math.ceil(n_over / (reliance.AI_WRONG / reliance.N_CASES)),
                             accuracy_disputes=reliance.n_two_proportions(ar["accuracy"], df["accuracy"]))
    # 18.5 and 18.6 override audit, trust calibration
    rows = audit.generate(SEED)
    per = audit.by_reviewer(rows, SEED)
    lab["audit"] = dict(n=len(rows), per=per, flags=audit.flags(per),
                        ai_vs_second=kappa([(x["ai"], x["second"]) for x in rows if x["second"] is not None]),
                        second_n=sum(x["second"] is not None for x in rows))
    tb = audit.trust_bands(rows)
    lab["trust"] = dict(bands=tb, ece=audit.ece(tb))
    # 18.7 accessibility
    lab["a11y"] = dict(draft=a11y.check(a11y.draft_surface()), revised=a11y.check(a11y.revised_surface()),
                       manual=a11y.MANUAL)
    # 18.8 competence
    lab["competence"] = dict(Q0=competence.assess("Q0"), Q2=competence.assess("Q2"), groups=competence.group_compare())
    # 18.9 adoption
    lab["adoption"] = adoption.lint()
    # 18.10 the plan
    needed = [p["scheduled"] for p in plans["ai-first"]]
    rev_sched = [p["scheduled"] for p in plans["banded"]]
    lab["plan"] = dict(draft=plan.lint(plan.draft_plan(), needed, len(lab["register"]["draft"])),
                       revised=plan.lint(plan.revised_plan(rev_sched), needed, len(lab["register"]["revised"])),
                       needed=needed, revised_scheduled=rev_sched)
    return lab


def _p(x):
    return f"{100 * x:.1f}%"


def format_report(lab: dict) -> str:
    L = []
    w = L.append
    w(f"{lab['desk']} (case {lab['case']}, seed {lab['seed']}) - fieldkit.review {REVIEW_VERSION}")
    w(lab["note"])
    w("")
    w(f"[18.1] Oversight register: {lab['register']['n']} decision points")
    w(f"  draft: {len(lab['register']['draft'])} findings")
    for pid, rule, msg in lab["register"]["draft"]:
        w(f"    {pid} {rule} {msg}")
    w(f"  revised: {len(lab['register']['revised'])} findings")
    w("")
    w(f"[18.2] Workload as a queue: {lab['daily']} disputes a day; objective P(wait > {WAIT_T_MIN:.0f} min) <= {WAIT_TARGET:.0%}, utilization <= {MAX_UTIL:.0%}, shrinkage {SHRINKAGE:.0%}")
    for arm, rows in lab["plans"].items():
        w(f"  {arm:13s} handle {HANDLES[arm]:.2f} min  at desk " + " ".join(f"{r['c']:2d}" for r in rows)
          + f"  = {sum(r['c'] for r in rows)} reviewer-hours; scheduled {sum(r['scheduled'] for r in rows)}")
    pk = max(lab["plans"]["ai-first"], key=lambda r: r["arrivals"])
    w(f"  peak hour {HOURS[pk['hour']]}:00: {pk['arrivals']} disputes, load {pk['load']:.2f} Erlangs, {pk['c']} reviewers, "
      f"utilization {_p(pk['util'])}, P(wait) {_p(pk['p_wait'])}, P(wait > {WAIT_T_MIN:.0f} min) {_p(pk['p_wait_gt_t'])}")
    sp = lab["split_peak"]
    w(f"  peak hour split: standard pool {sp['split']['standard']} + complex pool {sp['split']['complex']} = {sp['total']} reviewers, against {sp['pooled']} pooled")
    for beta, st in lab["sqrt"].items():
        w(f"  square-root staffing beta {beta}: " + " ".join(f"{c:2d}" for c in st))
    w(f"  simulation (20 days, Poisson arrivals, lognormal handle times):")
    for name, s in lab["sims"].items():
        w(f"    {name:32s} {s['reviewer_hours']:3d} reviewer-hours  P(wait > {WAIT_T_MIN:.0f} min) {_p(s['p_gt_t'])}  p90 wait {s['p90']:.1f} min  utilization {_p(s['util'])}")
    w("")
    t = lab["tlx"]
    w(f"[18.3] NASA-TLX example: raw {t['raw']:.1f}, weighted {t['weighted']:.1f}; tally " + ", ".join(f"{k} {v}" for k, v in t["tally"].items()))
    w("  stand-in detection model: " + ", ".join(f"{m} min {_p(p)}" for m, p in lab["p_detect"].items()))
    for k, v in lab["vigilance"].items():
        h, n = v["total"]; lo, hi = wilson(h, n)
        w(f"  {k:13s} catch trials {h}/{n} detected = {_p(h / n)} (95% CI {_p(lo)} to {_p(hi)})")
        for (a, b), (hh, nn) in v["bins"].items():
            if nn:
                lo, hi = wilson(hh, nn)
                w(f"      {a:3d}-{b:3d} min on task: {hh}/{nn} = {_p(hh / nn)} ({_p(lo)} to {_p(hi)})")
    w("  catch trials for +/- half-width at 85%: " + ", ".join(f"{hw:.2f} -> {n}" for hw, n in lab["catch_needed"].items()))
    w("")
    rel = lab["reliance"]
    w(f"[18.4] Review designs on {reliance.N_CASES} disputes (AI alone {_p(rel['ai_alone'])}; designed counts)")
    for arm, m in rel["arms"].items():
        w(f"  {arm:13s} accuracy {_p(m['accuracy'])} ({_p(m['accuracy_ci'][0])}-{_p(m['accuracy_ci'][1])})  "
          f"overreliance {_p(m['overreliance'])} ({_p(m['overreliance_ci'][0])}-{_p(m['overreliance_ci'][1])})  "
          f"underreliance {_p(m['underreliance'])}  caught {_p(m['caught'])}  prefer {_p(rel['prefer'][arm])}")
    w(f"  ai-first vs decide-first: overreliance p = {rel['p_overreliance_ai_vs_decide']:.4f}; accuracy p = {rel['p_accuracy_ai_vs_decide']:.3f}")
    ss = lab["study_size"]
    w(f"  study size (5% two-sided, 80% power): overreliance {ss['overreliance_wrong_cases']} wrong-draft cases per arm (about {ss['overreliance_disputes']} disputes); accuracy {ss['accuracy_disputes']:,} disputes per arm")
    for arm, e in lab["errors"].items():
        w(f"  {arm:13s} at {lab['monthly']:,} disputes a month: {e['total']:,.0f} wrong decisions ({e['accepted_wrong']:,.0f} wrong drafts kept or replaced by another wrong answer, {e['overrode_right']:,.0f} right drafts overridden)")
    w("")
    a = lab["audit"]
    w(f"[18.5] Override audit: {a['n']:,} decisions over 10 days, {a['second_n']} blind second reviews; AI vs second review kappa {a['ai_vs_second']:.3f}")
    for r, m in a["per"].items():
        w(f"  {r}: overrides {_p(m['override_rate'])}  median dwell {m['median_dwell']:.0f} s  under 20 s {_p(m['below_floor'])}  "
          f"kappa {m['kappa']:.2f} ({m['kappa_ci'][0]:.2f}-{m['kappa_ci'][1]:.2f}, n={m['second_n']})  "
          f"caught on disagreement {m['caught_disagree']}/{m['disagree_n']}")
    for r, why in a["flags"]:
        w(f"  FLAG {r}: " + "; ".join(why))
    w("")
    w(f"[18.6] Trust calibration by AI confidence band (AI expected calibration error {lab['trust']['ece']:.3f})")
    for b in lab["trust"]["bands"]:
        w(f"  {b['band']}: n={b['n']:,}  AI accuracy {_p(b['ai_acc'])} (second review {_p(b['ai_acc_second'])}, n={b['second_n']})  "
          f"reviewer agreement {_p(b['agree'])}  gap {100 * b['gap']:+.1f} pts  overreliance {_p(b['overreliance'])}")
    w("")
    x = lab["a11y"]
    w(f"[18.7] Accessibility (automated WCAG 2.2 checks): draft {len(x['draft'])} failures, revised {len(x['revised'])}")
    for sc, lvl, cid, msg in x["draft"]:
        w(f"  {sc:6s} {lvl:2s} {cid:16s} {msg}")
    w(f"  manual checks still required: {len(x['manual'])}")
    w("")
    c = lab["competence"]; g = c["groups"]
    w(f"[18.8] Unassisted proficiency checks ({competence.GOLD_N} gold disputes each)")
    for r in REVIEWERS:
        q0, q2 = c["Q0"][r], c["Q2"][r]
        w(f"  {r} ({q2['group']}): Q0 {q0['k']}/40 {q0['status']}; Q2 {q2['k']}/40 ({_p(q2['lo'])}-{_p(q2['hi'])}) {q2['status']}")
    w(f"  Q2 rotation {g['rotation'][0]}/160 vs AI drafts only {g['no_rotation'][0]}/160, p = {g['p']:.4f} (Q0 p = {g['p_q0']:.2f})")
    o = lab["sims"]["AI outage on ai-first staffing"]
    w(f"  takeover drill: AI down all day on ai-first staffing: P(wait > {WAIT_T_MIN:.0f} min) {_p(o['p_gt_t'])}, p90 wait {o['p90']:.1f} min")
    w("")
    w("[18.9] Adoption with counter-metrics")
    for wk in lab["adoption"]:
        h, n = wk["catch"]
        w(f"  week {wk['week']}: in tool {_p(wk['use'])}  shadow {_p(wk['shadow'])}  overrides {_p(wk['override'])}  dwell {wk['dwell']} s  "
          f"catch {h}/{n} = {_p(wk['detection'])}  TLX {wk['tlx']}" + (("  FLAG " + "; ".join(wk["flags"])) if wk["flags"] else ""))
    w("")
    p = lab["plan"]
    w(f"[18.10] Human review plan: draft {len(p['draft'])} findings, revised {len(p['revised'])}")
    for pid, msg in p["draft"]:
        w(f"  {pid} {msg}")
    w("  revised scheduled reviewers by hour: " + " ".join(f"{s:2d}" for s in p["revised_scheduled"]))
    return "\n".join(L) + "\n"
