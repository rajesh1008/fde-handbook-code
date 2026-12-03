"""Definitive Edition, Chapter 7 (Section 'Write the evaluation before the build'): what the 400-document run in
accuracy_run.py can show, the evaluation contract per step, and the scoring hours it commits the customer to.

The step counts come from accuracy_run.score() (400 synthetic documents; the model steps use STAND-IN error rates).
Targets, worse rates and minutes per document below are the author's illustrative inputs, not Caldwell figures.
Run: python de_eval_first.py bounds | contracts | hours
"""
import sys
import _path  # noqa: F401
import accuracy_run
from fieldkit import evalfirst as E

# step: (target silent rate, rate the evaluation must reject, owner, scorer)  -- illustrative
TARGETS = {
    "small: document type": (0.02, 0.04, "Anne Kessler", "Anne Kessler's adjusters"),
    "small: loss cause": (0.03, 0.06, "Anne Kessler", "Anne Kessler's adjusters"),
    "frontier: summary statements": (0.03, 0.06, "Anne Kessler", ""),   # first draft: scorer not yet named
}
MINUTES = {"det: policy number": 0.5, "det: received date": 0.5, "small: document type": 0.5,
           "small: loss cause": 1.0, "frontier: summary statements": 6.0, "rules: fast-track routing": 0.5}


def results():
    accuracy_run.rng.seed(47)          # the same 400 documents as accuracy_run.py, every call
    rows = accuracy_run.score()
    return [E.StepResult(k, k.split(":")[0], r["correct"], r["caught"], r["silent"]) for k, r in rows.items()]


def bounds():
    print(f"{'step':<32}{'n':>5}{'silent':>8}{'rate':>8}   95% interval     one-sided 95% upper")
    for r in results():
        lo, hi = E.silent_interval(r)
        print(f"{r.step:<32}{r.n:>5}{r.silent:>8}{r.silent / r.n:>8.2%}   {lo:6.2%} to {hi:6.2%}   {E.silent_upper(r):7.2%}")
    print("zero silent errors in n documents shows (one-sided 95%) at most:")
    for t in (0.01, 0.005, 0.001):
        print(f"  {t:.1%} silent  needs {E.docs_to_show(t):>5,} documents with none silent")


def contracts(draft=True):
    cs = []
    for step, (t, w, owner, scorer) in TARGETS.items():
        cs.append(E.contract_for(step, step.split(":")[0], t, w, owner, scorer if draft else (scorer or "two adjusters, disagreements to Anne Kessler")))
    return cs


def show_contracts():
    print(f"{'step':<32}{'target':>7}{'reject':>7}{'n':>6}{'c':>4}  pass at target  pass at reject  scorer")
    for c in contracts():
        print(f"{c.step:<32}{c.target:>7.1%}{c.worse:>7.1%}{c.n:>6}{c.c:>4}  {c.pass_at_target:>13.1%}  {c.pass_at_worse:>13.1%}  {c.scorer or 'NONE'}")
    steps = [(r.step, r.cls) for r in results()]
    lint = E.lint(steps, contracts())
    print("lint (first draft): " + ("clean" if not lint else f"{len(lint)} refusal(s)"))
    for x in lint: print("  " + x)
    lint2 = E.lint(steps, contracts(draft=False))
    print("lint (scorer named): " + ("clean" if not lint2 else f"{len(lint2)} refusal(s)"))


def hours():
    cs = contracts(draft=False)
    n = max(c.n for c in cs)
    print(f"one shared set of {n} documents, every step scored on it (minutes per document are stand-ins)")
    tot = 0.0
    for step, m in MINUTES.items():
        hrs = n * m / 60; tot += hrs
        print(f"  {step:<32}{m:>5.1f} min  {hrs:>6.1f} h")
    print(f"  {'total scorer hours':<32}{'':>9}  {tot:>6.1f} h  (customer staff time, before any second scoring)")
    print(f"  rescoring the whole set at a release costs the same again; the 400-document run costs {400 * sum(MINUTES.values()) / 60:.1f} h")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "bounds"
    {"bounds": bounds, "contracts": show_contracts, "hours": hours}[mode]()
