"""Chapter 1 lab (Definitive Edition): does this customer need forward deployed engineering?

Runs fieldkit.need over eight cases: the four customers of the book (source-manuscript fixtures with
illustrative scores and ranges) and four synthetic counterexamples. No model is called.

    python need_diagnostic.py            # all cases
    python need_diagnostic.py tidewater  # one case with a sensitivity sweep
"""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "fieldkit"))
from fieldkit.need import Case, Tri, diagnose, sensitivity, complexity_index  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent


def load_cases(path=HERE / "data" / "need_cases.json"):
    raw = json.loads(path.read_text())
    out = []
    for c in raw["cases"]:
        c = dict(c)
        for k in ("annual_value", "fde_hours", "p_with", "p_without"):
            c[k] = Tri(*c[k])
        out.append(Case(**c))
    return out


def money(x):
    s = "-" if x < 0 else ""
    x = abs(x)
    return f"{s}{x/1e6:.2f}M" if x >= 1e6 else f"{s}{x/1e3:.0f}k"


def report(cases):
    print(f"{'case':22} {'K':>5} {'O':>5} {'dp*':>6} {'E[dp]':>6} {'P(N>0)':>7} {'N P5':>8} {'N P50':>8} {'N P95':>8}  verdict")
    for c in cases:
        d = diagnose(c)
        print(f"{c.name:22} {d.K:5.2f} {d.O:5.2f} {d.breakeven_uplift:6.2f} {d.expected_uplift:6.2f} "
              f"{d.p_positive:7.2f} {money(d.n_p5):>8} {money(d.n_p50):>8} {money(d.n_p95):>8}  {d.verdict}")
    print()
    for c in cases:
        d = diagnose(c)
        print(f"{c.name}: {d.verdict}")
        for r in d.reasons:
            print(f"  - {r}")


def tidewater():
    c = next(x for x in load_cases() if x.name.startswith("Tidewater"))
    d = diagnose(c)
    print(f"{c.name}: verdict {d.verdict}, P(N>0)={d.p_positive:.2f}, break-even uplift {d.breakeven_uplift:.2f}")
    print("Sensitivity of P(N>0) to the customer's annual benefit V:")
    for f, p in sensitivity(c, "annual_value"):
        print(f"  V x {f:4.2f}  P(N>0) = {p:.2f}")
    print("Sensitivity of P(N>0) to FDE hours h:")
    for f, p in sensitivity(c, "fde_hours"):
        print(f"  h x {f:4.2f}  P(N>0) = {p:.2f}")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    if arg == "tidewater":
        tidewater()
    else:
        report(load_cases())
