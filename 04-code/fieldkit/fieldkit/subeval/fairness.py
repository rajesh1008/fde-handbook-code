"""Fairness metrics and a worked impossibility check (different prevalence, equal TPR and FPR).

The numeric demonstration uses designed Solstice lending counts. The incompatibility itself is the
standard result: when prevalences differ, a non-degenerate classifier cannot have equal TPR, equal FPR
and equal PPV across groups at once. Citations belong in the chapter after the papers are checked.
"""
from __future__ import annotations
from dataclasses import dataclass
from .rates import RateReport, report
from .world import Cell, lending_income


@dataclass(frozen=True)
class Gap:
    metric: str
    group_a: str
    group_b: str
    value_a: float
    value_b: float
    gap: float  # value_a - value_b


def _gap(metric: str, a: RateReport, b: RateReport, va, vb) -> Gap | None:
    if va is None or vb is None:
        return None
    return Gap(metric, a.group, b.group, va, vb, va - vb)


def pairwise_gaps(a: RateReport, b: RateReport) -> list[Gap]:
    out = []
    for name, fa, fb in (
        ("selection_rate", a.selection_rate, b.selection_rate),
        ("error_rate", a.error_rate, b.error_rate),
        ("abstain_rate", a.abstain_rate, b.abstain_rate),
        ("tpr", a.tpr, b.tpr),
        ("fpr", a.fpr, b.fpr),
        ("ppv", a.ppv, b.ppv),
    ):
        g = _gap(name, a, b, fa, fb)
        if g is not None:
            out.append(g)
    return out


def axis_gaps(cells: list[Cell]) -> list[Gap]:
    reps = [report(c) for c in cells if c.group != "overall"]
    out = []
    for i, a in enumerate(reps):
        for b in reps[i + 1:]:
            out.extend(pairwise_gaps(a, b))
    return out


@dataclass(frozen=True)
class Impossibility:
    """Lending slice: TPR and FPR match; PPV and selection do not, because prevalence differs."""
    group_high: str
    group_low: str
    prevalence_high: float
    prevalence_low: float
    tpr_high: float
    tpr_low: float
    fpr_high: float
    fpr_low: float
    ppv_high: float
    ppv_low: float
    tpr_equal: bool
    fpr_equal: bool
    ppv_equal: bool
    can_have_all_three: bool


def lending_impossibility(tol: float = 1e-12) -> Impossibility:
    high, low, _ = lending_income()
    rh, rl = report(high), report(low)
    tpr_eq = abs((rh.tpr or 0) - (rl.tpr or 0)) <= tol
    fpr_eq = abs((rh.fpr or 0) - (rl.fpr or 0)) <= tol
    ppv_eq = abs((rh.ppv or 0) - (rl.ppv or 0)) <= tol
    return Impossibility(
        high.group, low.group,
        high.y1 / high.n, low.y1 / low.n,
        rh.tpr or 0, rl.tpr or 0,
        rh.fpr or 0, rl.fpr or 0,
        rh.ppv or 0, rl.ppv or 0,
        tpr_eq, fpr_eq, ppv_eq,
        not (tpr_eq and fpr_eq and not ppv_eq),  # False: the three cannot hold together here
    )
