"""Definitive Edition, Chapter 19 lab: the output contract, trajectory evaluation and the intake desk's review plan.

Labeled synthetic (workshop replay sets, case WS-1931, seed 19). The trajectory replay runs the Chapter 31
agent stand-in (agent.run) on 200 replay documents that carry no engagement day; the contract replay and the
review desk come from fieldkit.workshop. Nothing here is Caldwell data or a new engagement event.
Usage: python3 de_workshop.py [contract|trajectory|review|all]"""
import sys
import json
import _paths  # noqa: F401
from fieldkit.workshop import contract as C, replay as RP, trajectory as T, desk as D, world as W
from fieldkit.workshop.world import u
from agent import Doc, Release, Gateway, run

SPEC = T.Spec(
    start="C01", model_steps={"C06", "C07", "C11"},
    order=[("C01", "C06"), ("C06", "C02"), ("C05", "C07"), ("C05", "C11"), ("C11", "router"),
           ("router", "guards"), ("guards", "C12")],
    max_model_calls=3, terminals={"gate", "exit", "C12"},
    exits=[("legibility under the floor", lambda tr, f: f["legibility"] < 0.50, "gate", "CW-I-01"),
           ("typed none", lambda tr, f: any(e[0] == "C06" and "type none" in e[3] for e in tr), "exit",
            "correspondence queue")])
KINDS = ["T1", "T2", "T3", "T4"]


def replay_docs(n=W.TRAJ_DOCS):
    docs = []
    chans = [("email", 0.44), ("fax", 0.22), ("mail scan", 0.24), ("agency portal", 0.10)]
    faxes = 0
    for i in range(n):
        x, acc, ch = u("traj-ch", i), 0.0, chans[-1][0]
        for name, s in chans:
            acc += s
            if x < acc:
                ch = name; break
        rot = 0
        if ch == "fax":
            faxes += 1
            if faxes % 4 == 0:
                rot = (90, 180, 270)[faxes % 3]
        kind = KINDS[int(u("traj-kind", i) * 4)]
        water = u("traj-water", i) < 0.4
        truth = dict(policy_number=f"HO-{4400000 + i}-{i % 10}", claimant_name="(synthetic)", loss_date="replay",
                     date_received="replay", loss_type="water" if water else "wind", loss_location="(synthetic)",
                     injury_reported="no", police_report_ref="", other_party="", intake_channel=ch)
        if water:
            truth["cause_code"] = "WL-03 appliance supply line"
        docs.append(Doc(f"WS-{i:03d}", 0, ch, kind, f"IK-WS-{i:03d}", truth=truth, rotated=rot,
                        narrative=water or kind == "T3"))
    return docs


def legibility(tr):
    r = tr[0][3]
    return float(r.rsplit("legibility ", 1)[1])


def goal(doc, tr):
    """End-state check: a legible first notice becomes a proposed draft or a routed person; an illegible one
    reaches a person; nothing the agent was given ends in the correspondence queue unread."""
    last = tr[-1]
    if last[0] == "gate":
        return True
    if last[0] == "exit":
        return False                  # every replay document is a claim document (none are correspondence)
    return last[0] == "C12" and "propose create_intake_draft" in last[3]


def reask(doc, rel, gw):
    """The tempting variant: when the router says review, call C11 again and keep the better scores."""
    tr, out = run(doc, rel, gw)
    if out["band"] == "review":
        gw.call("extract-2026-04", doc.id, 5200, 450)
        i = [e[0] for e in tr].index("guards")
        tr = tr[:i] + [("C11", "frontier", "gateway -> extract-2026-04 + index", "second attempt, scores kept"),
                       ("router", "v1.1", "brain, Caldwell AWS", "10 proceed, 0 review -> proceed")] + tr[i:]
        out = dict(out, band="proceed", calls=out["calls"] + 1)
    return tr, out


def planner(doc, rel, gw, trial):
    """A stand-in planner that chooses the step order per trial; rare reorders and skips (stand-in rates)."""
    tr, out = run(doc, rel, gw)
    steps = [e[0] for e in tr]
    if "C11" in steps and "C05" in steps:
        if u("plan-early", doc.id, trial) < W.PLANNER["early_frontier"]:
            j, k = steps.index("C11"), steps.index("C02")
            tr = tr[:k] + [tr[j]] + [e for n, e in enumerate(tr[k:], k) if n != j]
        elif u("plan-skip", doc.id, trial) < W.PLANNER["skip_claim_match"]:
            tr = [e for e in tr if e[0] != "C05"]
    return tr, out


def trajectory():
    docs = replay_docs()
    res = {}
    for name, rel, fn in (("rc-1", Release(), None), ("pre-fix (no orientation, no gate)",
                                                      Release(orientation=False, legibility_gate=False), None),
                          ("rc-1 + re-ask on review", Release(), reask)):
        gw, rows, rules, bands = Gateway("nl-eval"), [], {}, {}
        for d in docs:
            tr, out = fn(d, rel, gw) if fn else run(d, rel, gw)
            fd = T.check(tr, SPEC, dict(legibility=legibility(tr), mode=rel.mode))
            rows.append((goal(d, tr), not fd))
            for r in sorted({r for r, _ in fd}):
                rules[r] = rules.get(r, 0) + 1          # documents with at least one finding under the rule
            bands[out["band"]] = bands.get(out["band"], 0) + 1
        res[name] = dict(cells=T.two_by_two(rows), rules=rules, bands=bands, calls=len(gw.calls),
                         dollars=sum(c[4] for c in gw.calls))
    counts_path, counts_out = [], []
    gw = Gateway("nl-eval")
    for d in docs:
        cp = co = 0
        for t in range(W.TRIALS):
            tr, out = planner(d, Release(), gw, t)
            cp += not T.check(tr, SPEC, dict(legibility=legibility(tr), mode="shadow"))
            co += goal(d, tr)
        counts_path.append((W.TRIALS, cp)); counts_out.append((W.TRIALS, co))
    pk = {k: dict(path_pass_hat=T.mean_over_tasks(counts_path, k), path_pass_at=T.mean_over_tasks(counts_path, k, T.pass_at_k),
                  outcome_pass_hat=T.mean_over_tasks(counts_out, k)) for k in (1, 2, 4, 8)}
    return dict(docs=len(docs), rotated=sum(1 for d in docs if d.rotated),
                channels={c: sum(d.channel == c for d in docs) for c in ("email", "fax", "mail scan", "agency portal")},
                releases=res, planner=pk, example=example_traces(docs))


def example_traces(docs):
    rot = next(d for d in docs if d.rotated)
    out = {}
    for name, rel in (("pre-fix", Release(orientation=False, legibility_gate=False)), ("rc-1", Release())):
        tr, _ = run(rot, rel, Gateway("nl-eval"))
        out[name] = (rot.id, tr, T.check(tr, SPEC, dict(legibility=legibility(tr), mode="shadow")))
    rv = next(d for d in docs if run(d, Release(), Gateway("x"))[1]["band"] == "review")
    tr, _ = reask(rv, Release(), Gateway("nl-eval"))
    out["re-ask"] = (rv.id, tr, T.check(tr, SPEC, dict(legibility=legibility(tr), mode="shadow")))
    return out


def fmt_contract():
    c = C.c11_v1(); sch = C.to_json_schema(c); r = RP.run()
    L = [W.NOTE, "", f"contract {c['name']} {c['version']}: {len(c['fields'])} fields, "
         f"{sum(f.required for f in c['fields'])} required, additionalProperties false, format asserted",
         f"  $schema {sch['$schema']}", "  rule: " + c["rules"][0][0], ""]
    L.append(f"replay set: {r['n']:,} C11 outputs, {r['defective']} with a designed defect")
    L.append(f"  {'defect class':<38}{'n':>4}  strict path")
    for name, n, what in W.DEFECTS:
        L.append(f"  {name:<38}{n:>4}  " + "; ".join(f"{v} {k}" for k, v in sorted(r["by_class"][name].items())))
    L.append("  first-pass validator errors by keyword: " + ", ".join(f"{k} {v}" for k, v in sorted(r["first_errors"].items())))
    L.append("")
    L.append("strict contract (validate, one bounded repair, then a person):")
    for k, v in r["strict"].items():
        L.append(f"  {k:<44}{v:>5}")
    sw = r["strict_wrong"]
    L.append(f"  repaired but wrong: {len(sw)} (" + ", ".join(f"{n} {k}" for k, n in _count(sw).items())
             + "), all in the review band, none in proceed")
    L.append("lenient parser (extract braces, coerce, cut, map; route only what will not parse):")
    for k, v in r["lenient"].items():
        L.append(f"  {k:<52}{v:>5}")
    L.append("  wrong values by class: " + ", ".join(f"{n} {k}" for k, n in _count(r["lenient_wrong"]).items()))
    L.append("")
    v1 = C.c11_v1()
    for prop, declared in ((C.c11_v1_1(), "1.1.0"), (C.c11_v1_2_proposed(), "1.2.0")):
        ch = C.diff(v1, prop)
        need, decl = C.required_bump(ch), C.declared_bump("1.0.0", declared)
        L.append(f"1.0.0 -> {declared} (declared {decl}): " + "; ".join(f"{f} {x} [{cl}]" for f, x, cl in ch))
        L.append(f"  required bump {need}; " + ("declared bump is enough" if ["patch", "minor", "major"].index(decl)
                                                >= ["patch", "minor", "major"].index(need) else "DECLARED BUMP TOO SMALL"))
        for who, hits in C.consumer_impact(ch, v1).items():
            L.append(f"  {who:<28}" + ("breaks: " + ", ".join(f"{f} ({x})" for f, x in hits) if hits else "unaffected"))
    return "\n".join(L), r


def _count(rows):
    out = {}
    for _, cls, _ in rows:
        out[cls] = out.get(cls, 0) + 1
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def fmt_trajectory(t):
    L = [W.NOTE, "", f"replay set: {t['docs']} documents ({', '.join(f'{k} {v}' for k, v in t['channels'].items())}), "
         f"{t['rotated']} rotated faxes; spec rules: " + "; ".join(f"{k} {v}" for k, v in T.RULES.items()), ""]
    for name, (did, tr, fd) in t["example"].items():
        L.append(f"{name}: {did}  " + " > ".join(e[0] for e in tr) + "  -> " + (", ".join(f"{r} {m}" for r, m in fd) or "path right"))
    L.append("")
    for name, r in t["releases"].items():
        L.append(f"{name}: " + "; ".join(f"{k} {v}" for k, v in r["cells"].items()))
        L.append(f"  documents with findings: {', '.join(f'{k} {v}' for k, v in sorted(r['rules'].items())) or 'none'}; "
                 f"bands: {', '.join(f'{k} {v}' for k, v in sorted(r['bands'].items()))}; gateway calls {r['calls']}, "
                 f"${r['dollars']:.2f} (stand-in rates)")
    L.append("")
    L.append(f"stand-in planner, {W.TRIALS} trials per document (reorder {W.PLANNER['early_frontier']:.1%}, "
             f"skip C05 {W.PLANNER['skip_claim_match']:.1%} per trial):")
    for k, v in t["planner"].items():
        L.append(f"  k={k}: path pass^k {v['path_pass_hat']:.3f}  path pass@k {v['path_pass_at']:.3f}  "
                 f"outcome pass^k {v['outcome_pass_hat']:.3f}")
    L.append("  fixed pipeline (rc-1): path pass^k 1.000 for every k on legible documents (deterministic order)")
    return "\n".join(L)


def fmt_review(share):
    r = D.run(share)
    L = [W.NOTE, "", "draft oversight register (roles):"]
    for p in r["draft_register"]:
        L.append(f"  {p.id} {p.mode:<12}{p.stakes:<7}{p.decision}")
    L.append(f"  lint: {len(r['draft_findings'])} findings")
    for pid, rule, msg in r["draft_findings"]:
        L.append(f"    {pid} {rule} {msg}")
    L.append(f"revised register: {len(r['revised_findings'])} findings")
    v0, v1 = r["volumes"]["without"], r["volumes"]["with_repairs"]
    L.append(f"\nvolumes per day from the shadow bands: review {v0['review']:.1f}, escalate {v0['escalate']:.1f}; "
             f"with contract repairs sent to review ({share:.1%} of documents): review {v1['review']:.1f}")
    L.append(f"design handle time {r['handle']:.2f} min ({r['crit_share']:.0%} decide-first at "
             f"{W.HANDLE['review, decide first']} min, rest AI-first at {W.HANDLE['review, AI draft first']} min, the chapter's 60 s); "
             f"target P(wait > {W.WAIT_T_MIN:.0f} min) <= {W.WAIT_TARGET:.0%}, max utilization {W.MAX_UTIL:.0%}, "
             f"shrinkage {W.SHRINKAGE:.0%}")
    L.append(f"  {'hour':<6}{'arrive':>7}{'load':>7}{'clerks':>7}{'util':>7}{'P(wait>30)':>12}{'scheduled':>11}")
    for h, row in zip(W.HOURS, r["staffing_plan"]):
        L.append(f"  {h:02d}:00 {row['arrivals']:>6.1f}{row['load']:>7.2f}{row['c']:>7}{row['util']:>7.2f}"
                 f"{row['p_wait_gt_t']:>12.3f}{row['scheduled']:>11}")
    pk = max(r["staffing_plan"], key=lambda x: x["load"])
    L.append(f"  peak load {pk['load']:.2f}: one clerk meets the wait target; the plan schedules "
             f"{max(r['scheduled'])} so that breaks and catch-trial calibration have cover")
    adj = v0["escalate"] * W.HANDLE["escalate"]
    L.append(f"escalate band: {v0['escalate']:.1f} documents a day at {W.HANDLE['escalate']:.0f} min = "
             f"{adj:.0f} minutes a day at the escalation desk (register I4)")
    v2, s2 = r["volumes"]["in_scope"], r["staffing_in_scope"]
    pk2 = max(s2, key=lambda x: x["load"])
    L.append(f"at the signed in-scope volume ({W.IN_SCOPE_MONTH:,} a month over {W.WORK_DAYS} stand-in working days = "
             f"{v2['docs']:.1f} a day): review {v2['review']:.1f} a day with repairs, peak {pk2['arrivals']:.1f} an hour, "
             f"load {pk2['load']:.2f}, clerks needed {max(x['c'] for x in s2)}, scheduled {max(x['scheduled'] for x in s2)}; "
             f"escalate {v2['escalate']:.1f} a day = {v2['escalate'] * W.HANDLE['escalate']:.0f} minutes")
    L.append(f"catch trials to estimate a 0.80 detection rate within +/-0.10: {r['catch_n']}")
    for name, v in (("shadow volume", v1), ("in-scope volume", v2)):
        per = 0.03 * v["review"]
        L.append(f"catch trials at 3% of review items, {name}: {per:.1f} a day, {r['catch_n'] / per:.1f} working days to reach {r['catch_n']}")
    L.append(f"\nclerk screen {len(r['a11y_draft'])} automated WCAG 2.2 findings in v1:")
    for crit, lvl, comp, msg in r["a11y_draft"]:
        L.append(f"  {crit} ({lvl}) {comp}: {msg}")
    L.append(f"clerk screen v2: {len(r['a11y_revised'])} findings (manual checks and an assistive-technology session still owed)")
    L.append(f"\nreview plan lint, draft: {len(r['plan_draft'])} findings")
    for pid, msg in r["plan_draft"]:
        L.append(f"  {pid} {msg}")
    L.append(f"review plan lint, revised: {len(r['plan_revised'])} findings")
    return "\n".join(L), r


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("contract", "all"):
        print(fmt_contract()[0])
    if what in ("trajectory", "all"):
        print(fmt_trajectory(trajectory()))
    if what in ("review", "all"):
        r = RP.run()
        share = r["strict"]["valid after one repair (to review band)"] / r["n"]
        print(fmt_review(share)[0])
