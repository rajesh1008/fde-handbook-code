"""Definitive Edition, Chapter 21 lab: fairness as a governance decision, contestability and decision
provenance, the purpose register and DPIA screen, retention and erasure through derived stores, generated
cards, and the assurance crosswalk with a public-sector overlay.

Labeled synthetic (case GV-2122, seed 22, the Solstice Decision Desk's stand-in credit-line unit). Counts are
designed, not sampled; people and documents are fictional; nothing here is customer data or an engagement
event, and nothing here decides whether a law applies (that is counsel's field).
Usage: python3 de_governance.py [fairness|contest|purposes|retention|cards|crosswalk|public|all]"""
import sys
import _paths  # noqa: F401
from fieldkit.governance import (world as W, fairness as F, contest as C, purposes as P, retention as R,
                                 cards as K, crosswalk as X, sources as S)
from fieldkit.governance.world import NOTE

BASE = "M0 base (with device signal)"


def fairness():
    print("Lending: approval impact ratio (62 and over / under 62) with Katz 95% interval, and bad rate among approvals")
    out, pick = F.lda_search(W.LENDING, BASE, W.TOLERANCE_POINTS, "under 62", "62 and over")
    for o in out:
        print(f"  {o['model']:<32} IR {o['ir']:.3f} [{o['ir_lo']:.3f}, {o['ir_hi']:.3f}]  bad {100 * o['bad']:.2f}%"
              f"  (+{o['d_bad']:.2f} pts)  {'within' if o['within'] else 'outside'} tolerance")
    print(f"  owner's tolerance: +{W.TOLERANCE_POINTS} pts of bad rate; chosen: {pick}")
    for axis in ("sex", "race"):
        top, rows = F.impact_table(W.employ_by(axis), 0.02)
        print(f"Employment screen by {axis} (reference: {top}; 2% exclusion; unknown category {W.EMPLOY_UNKNOWN}, reported, not in ratios):")
        for r in rows:
            if r["excluded"]:
                print(f"  {r['cat']:<38} {r['k']:>3}/{r['n']:<4} rate {r['rate']:.3f}  excluded from ratios (<2% of data); n, rate and the auditor's justification still reported")
            else:
                print(f"  {r['cat']:<38} {r['k']:>3}/{r['n']:<4} rate {r['rate']:.3f}  IR {r['ir']:.3f} [{r['ir_lo']:.3f}, {r['ir_hi']:.3f}]  {r['screen']}")
    top, rows = F.impact_table(W.employ_cells(), 0.02)
    low = [r for r in rows if not r["excluded"] and r["ir"] < 0.8]
    print(f"Intersections sex x race: {len(low)} cells below 4/5 that neither axis shows alone:")
    for r in low:
        print(f"  {r['cat']:<44} n={r['n']:<4} IR {r['ir']:.3f} [{r['ir_lo']:.3f}, {r['ir_hi']:.3f}]")
    for v in ("v1", "v2"):
        f = F.lint_record(W.records(v), S.SOURCES)
        print(f"Fairness decision record {v}: {len(f)} findings")
        for rule, msg in f:
            print(f"  {rule} {msg}")


def contest():
    for v in ("v1", "v2"):
        l = C.lint(W.declines(v))
        print(f"Adverse outcomes {v} (40 declines): reason findings {len(l['reason'])}, path findings {len(l['path'])}, "
              f"provenance findings {len(l['provenance'])}")
        for k in ("reason", "path", "provenance"):
            for x in l[k][:2]:
                print(f"  {k}: {x}")
    d = W.declines("v2")[0]
    print(f"Example v2 notice {d['id']}: principal reasons {d['reasons']}; path: {d['path']}; within {d['deadline_days']} days")
    print(f"  provenance: {d['prov']}")
    a = C.appeals(W.declines("v2"))
    print(f"Appeals: {a['appealed']} of {a['n']} appealed, {a['replayed']} replayed from provenance, {a['overturned']} overturned, "
          f"{a['late']} past the 30-day deadline")
    print(f"  overturn causes (feed back to the data owner, Ch 15.19): {a['overturn_reasons']}")


def purposes():
    for v in ("v1", "v2"):
        f = P.lint(W.purposes(v))
        print(f"Purpose register {v}: {len(W.purposes(v))} purposes, {len(f)} findings")
        for rule, pid, msg in f:
            print(f"  {rule} {pid}: {msg}")
    for p in W.purposes("v2"):
        hit = P.screen(p)
        if hit:
            print(f"Art 35(3) screen {p['id']}: hits {hit}; DPIA {p.get('dpia') or 'missing'}")


def retention():
    for v in ("v1", "v2"):
        f = R.lint(W.stores(v))
        print(f"Retention schedule {v}: {len(W.stores(v))} stores, {len(f)} findings")
        for rule, sid, msg in f:
            print(f"  {rule} {sid}: {msg}")
    print("Windows (v2): store, set, floor, ceiling")
    for s in W.stores("v2"):
        (lo, lo_src), (hi, hi_src) = R.window(s)
        print(f"  {s['id']} {s['name']:<58} set {s['set_days']!s:>5} d  floor {lo or '-':>5}  ceiling {hi or '-':>5}")
    reached, actions = R.erase(W.stores("v2"), ["S01", "S04", "S13"])
    print(f"Erasure request for one applicant held in S01, S04 and S13 reaches {len(reached)} stores:")
    for sid, a in actions:
        print(f"  {sid}: {a}")


def cards():
    for v in ("v1", "v2"):
        f = [x for c in W.cards(v) for x in K.lint(c)]
        print(f"Cards {v}: {len(W.cards(v))} cards, {len(f)} findings")
        for x in f:
            print(f"  {x[0]} {x[1]}: {x[2]}")
    print(f"Model card sections (Mitchell et al. 2019): {', '.join(K.MODEL_CARD)}")
    print(f"Datasheet sections (Gebru et al. 2021): {', '.join(K.DATASHEET)}")


def crosswalk():
    f = X.lint(W.controls("v1"), sources=W.sources_v1())
    print(f"Crosswalk v1 (imported template): {len(W.controls('v1'))} controls, {len(f)} findings")
    for rule, cid, msg in f:
        print(f"  {rule} {cid}: {msg}")
    f = X.lint(W.controls("v2"))
    print(f"Crosswalk v2: {len(W.controls('v2'))} controls, {len(f)} findings")
    fw, n_ev, reuse = X.coverage(W.controls("v2"))
    print(f"  {n_ev} evidence artifacts serve {sum(fw.values())} mappings ({reuse:.2f} sources per artifact)")
    for k, n in fw.items():
        print(f"  {k:<15} {S.SOURCES[k]['status']:<10} {n:>2} controls")


def public():
    for k, p in W.PROFILES.items():
        before = X.overlay(W.controls("v2"), p)
        after = X.overlay(W.controls("v2") + W.public_controls(), p)
        print(f"{p['name']}: {len(p['items'])} items, {len(before)} unmapped by the lender's crosswalk, {len(after)} after the overlay")
        for src, cl in before:
            print(f"  gap: {src} {cl}")


FNS = {"fairness": fairness, "contest": contest, "purposes": purposes, "retention": retention, "cards": cards,
       "crosswalk": crosswalk, "public": public}

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    print(NOTE)
    if what == "all":
        for f in FNS.values():
            f(); print()
    else:
        FNS[what]()
