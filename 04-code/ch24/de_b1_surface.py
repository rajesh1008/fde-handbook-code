"""Definitive Edition, Chapter 13, backfill B1 lab: usability testing and accessibility of the delivered end-user
surface, and voice and photo inputs.

Labeled synthetic (case UX-1321 for the usability study and the card, case VX-1321 for voice and photos;
seed 21). The insurer (Wrenfield Mutual), adjusters, tasks, problems, times, questionnaire answers, calls,
transcripts, photos, latencies and recognizer behavior are stand-ins. None is Caldwell data and none is a new
engagement event; no vendor's speech engine or model was measured.
Usage: python3 de_b1_surface.py [plan|study|a11y|voice|photos|all]"""
import sys
import _paths  # noqa: F401
from fieldkit.usability import plan as PL, study as ST, stats as SS, surface as SF, sus as SU
from fieldkit.multimodal import voice as V, photos as P

NOTE = "Labeled synthetic (seed 21): stand-in insurer, users, calls and photos; not customer data, not an engagement event."


def plan():
    print("Usability test plan lint, rules U1-U10 (case UX-1321, labeled synthetic)")
    for name, p in (("draft", PL.draft_plan()), ("revised", PL.revised_plan())):
        f = PL.lint(p)
        print(f"  {name} plan '{p['name']}': {len(f)} findings")
        for rule, msg in f:
            print(f"    {rule} {msg}")


def _round(label, r):
    print(f"  {label}: {r['n']} participants")
    print(f"    {'task':<5}{'success':>8}  {'adjusted Wald 95%':>19}  {'plain Wald':>13}  {'geo-mean s':>10}  {'95% interval':>14}")
    for t, v in r["task"].items():
        aw, w, tm = v["aw"], v["wald"], v["time"]
        print(f"    {t:<5}{v['x']:>5}/{v['n']}  {aw[1]:>9.2f} to {aw[2]:.2f}  {w[1]:>6.2f} to {w[2]:.2f}  {tm[0]:>10.0f}  {tm[1]:>6.0f} to {tm[2]:.0f}")
    m, lo, hi = r["sus_ci"]
    print(f"    SUS scores {', '.join(f'{s:.1f}' for s in r['sus'])}; mean {m:.1f} (95% t interval {lo:.1f} to {hi:.1f})")
    print(f"    problems coded: evaluator A {len(r['seen_a'])}, evaluator B {len(r['seen_b'])}, union {len(r['coded'])}; "
          f"any-two agreement {r['agreement']:.2f}")
    print(f"    in the design but never seen: {', '.join(r['never_seen']) or 'none'}")
    print(f"    L estimated from the study {r['L_hat']:.3f}; L built into the stand-in design {r['true_L']:.3f}")


def study():
    print("Two-round usability study of the in-suite claims card (Wrenfield Mutual stand-in, case UX-1321, labeled synthetic)")
    r = ST.run()
    _round("Round 1 (card v1, 12 problems in the design)", r["r1"])
    by = {p.pid: p for p in ST.PROBLEMS + [ST.NEW_IN_V2]}
    print("  Problems coded in round 1 (severity 4 blocks the task):")
    for pid in sorted(r["r1"]["coded"]):
        p = by[pid]
        print(f"    {pid} sev {p.severity} {p.task}: {p.text}")
    print(f"  Fixed before round 2: {', '.join(r['fixed'])}")
    _round("Round 2 (card v2: unfixed problems plus one introduced by a fix)", r["r2"])
    print("  Problems coded in round 2:")
    for pid in sorted(r["r2"]["coded"]):
        p = by[pid]
        print(f"    {pid} sev {p.severity} {p.task}: {p.text}")
    print(f"  Pilot gate (no open severity 3-4 problem; each of T1-T5 succeeded at least {r['r2']['n'] - 1}/{r['r2']['n']}): "
          f"{r['gate']}; open: {', '.join(r['gate_open']) or 'none'}")
    print("Problem discovery, 1 - (1 - L)^n (Nielsen and Landauer, 1993):")
    for L, why in ((0.31, "Nielsen's typical value"), (r["r1"]["L_hat"], "estimated from round 1"), (r["r1"]["true_L"], "built into the stand-in design")):
        print(f"  L = {L:.3f} ({why}): n=5 finds {SS.discovered(L, 5):.0%}, n=6 {SS.discovered(L, 6):.0%}, "
              f"n=10 {SS.discovered(L, 10):.0%}; n for 85% = {SS.users_needed(L, 0.85)}")
    print("What six successes in six trials can claim (adjusted Wald 95% lower bound): "
          f"{SS.adjusted_wald(6, 6)[1]:.2f}; plain Wald: {SS.wald(6, 6)[1]:.2f}")
    print(f"SUS scoring check: all answers 3 -> {SU.score([3] * 10):.1f}; naive average of raw answers -> {SU.naive_score([3] * 10):.1f}; "
          f"best answers (5,1,5,1,...) -> {SU.score([5, 1] * 5):.1f}, naive -> {SU.naive_score([5, 1] * 5):.1f}")


def a11y():
    print("Accessibility of the end-user card (WCAG 2.2 automated checks; owner of each finding)")
    for card in (SF.draft_card(), SF.revised_card()):
        f = SF.check(card)
        ours = [x for x in f if x[3] == "ours"]
        print(f"  {card['name']}: {len(f)} finding{'s' if len(f) != 1 else ''} ({len(ours)} ours, {len(f) - len(ours)} host)")
        for sc, lvl, cid, owner, msg in f:
            print(f"    {sc:<6} {lvl:<3} {cid:<15} {owner:<5} {msg}")
    print("  Manual checks no specification can pass:")
    for sc, lvl, owner, what in SF.MANUAL:
        print(f"    {sc:<6} {lvl:<3} {owner:<7} {what}")


def voice():
    print("Voice intake: word error rate against critical-slot error (400 stand-in first-notice calls, case VX-1321)")
    calls = V.make_calls()
    for name, r in V.score_asr(calls).items():
        sw = r["slot_wrong"]
        print(f"  {name:<24} WER {r['wer']:.1%}; wrong policy {sw['policy']}, phone {sw['phone']}, loss day {sw['loss_day']}; "
              f"calls with any wrong slot {r['calls_with_wrong_slot']}/{r['n']}")
    print("  Read-back confirmation (caller catches a wrong read-back 85% of the time; keypad after two failed attempts):")
    for name in V.CONFIGS:
        c = V.confirm(calls, name)
        print(f"    {name:<24} slots wrong after confirmation {c['wrong_after']}/{c['slots']}; read-back turns {c['read_back_turns']}; keypad entries {c['keypad']}")
    print("  Turn latency after the caller stops (10,000 simulated turns, milliseconds):")
    for e in (400, 700):
        lt = V.latency(endpoint_ms=e)
        print(f"    endpoint wait {e} ms: answer p50 {lt['answer_p50']:.0f}, p95 {lt['answer_p95']:.0f}; "
              f"callers cut off mid-sentence {V.cut_off_rate(e):.1%}")
    lt = V.latency(endpoint_ms=700, ack=True)
    print(f"    endpoint 700 ms with a pre-synthesized acknowledgement: first sound p50 {lt['first_sound_p50']:.0f}, "
          f"p95 {lt['first_sound_p95']:.0f}; answer p95 unchanged {lt['answer_p95']:.0f}")
    print(f"  Barge-in: worst case from the caller's first sound to silence {V.barge_in_stop_ms()} ms "
          "(3 voice frames of 30 ms plus a 120 ms playback buffer)")


def photos():
    print("Claim photos at intake (stand-in set, case VX-1321)")
    ph = P.make_photos(); r = P.intake(ph)
    print(f"  {r['n']} photos on {r['claims']} claims")
    print(f"  below the {P.MIN_LONG_EDGE}-pixel long-edge floor: {len(r['low_res'])} (ask for a sharper photo)")
    print(f"  no capture metadata: {len(r['no_meta'])} (recorded, not a signal)")
    print(f"  capture time more than 14 days before the reported loss: {len(r['early'])} (question for the adjuster)")
    print(f"  exact repeats inside one claim: {len(r['same_claim_dupes'])} (deduplicated)")
    print(f"  same image on two different claims: {len(r['cross_claim'])} pairs: "
          + "; ".join(f"{a} and {b}" for a, b in r["cross_claim"]) + " (adjuster review)")
    acc = sum(v == ["accept"] for v in r["routes"].values())
    print(f"  accepted with no question: {acc}; routed to a person or back to the sender: {r['n'] - acc}")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("plan", plan), ("study", study), ("a11y", a11y), ("voice", voice), ("photos", photos)):
        if what in (name, "all"):
            fn(); print()
    print(NOTE)
