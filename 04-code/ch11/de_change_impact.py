"""Definitive Edition lab (Chapter 5): change on the desk.
Lints Greystone's change-impact register for the two-clinic pilot, as drafted (v0) and as revised (v1).
Stand-in data from greystone_change.py."""
import _path  # noqa: F401
import sys
from fieldkit.adoption import lint, load_summary
import greystone_change as g


def show(label, reg):
    f = lint(reg)
    nb = sum(1 for x in f if x[0] == "BLOCK"); nw = len(f) - nb
    print(f"{label}: {reg.customer}, pilot go-live day {reg.go_live_day}; {len(reg.roles)} roles; {nb} BLOCK, {nw} WARN")
    for lvl, role, msg in f:
        print(f"  {lvl:<5} {role}: {msg}")
    print("  verdict:", "NOT READY to promise a go-live date" if nb else "ready to plan; warnings go in the weekly status")
    return f


which = sys.argv[1] if len(sys.argv) > 1 else "all"
if which in ("v0", "all"):
    show("Change-impact register v0 (as drafted)", g.V0)
if which in ("v1", "all"):
    show("Change-impact register v1 (revised)", g.V1)
if which in ("load", "all"):
    print("Weekly hours moved per person and per role (v1)")
    print(f"  {'role':<42}{'people':>7}{'net h/person':>13}{'net h/role':>11}")
    for role, n, per, tot in load_summary(g.V1):
        print(f"  {role:<42}{n:>7}{per:>+13.1f}{tot:>+11.1f}")
    print(f"  {'total':<42}{sum(n for _, n, _, _ in load_summary(g.V1)):>7}{'':>13}{sum(t for *_, t in load_summary(g.V1)):>+11.1f}")
