"""Subgroup error, abstention and interval arithmetic (Wilson and Clopper-Pearson)."""
from __future__ import annotations
from dataclasses import dataclass
from .. import acceptance as acc
from .world import Cell


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Two-sided Wilson interval on a k/n rate."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    z2 = z * z
    den = 1 + z2 / n
    center = (p + z2 / (2 * n)) / den
    half = z * ((p * (1 - p) / n + z2 / (4 * n * n)) ** 0.5) / den
    return max(0.0, center - half), min(1.0, center + half)


def error_interval(errors: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Two-sided exact (Clopper-Pearson) interval on the error rate."""
    lo_acc, hi_acc = acc.clopper_pearson(errors, n, conf)
    return 1 - hi_acc, 1 - lo_acc


def error_upper(errors: int, n: int, conf: float = 0.95) -> float:
    """One-sided exact upper bound on the error rate."""
    return acc.error_upper_bound(errors, n, conf)


def claim_supported(errors: int, n: int, target: float, conf: float = 0.95) -> bool:
    """True only when the one-sided exact upper bound is at or below the target."""
    if n <= 0:
        return False
    return error_upper(errors, n, conf) <= target


def n_to_show(target_error: float, conf: float = 0.95) -> int:
    """Smallest n with zero errors whose one-sided upper bound is at or below target_error."""
    return acc.zero_failure_n(1 - target_error, conf)


@dataclass(frozen=True)
class RateReport:
    domain: str
    axis: str
    group: str
    n: int
    errors: int
    abstain: int
    accepts: int
    declines: int
    y1: int
    y0: int
    tp: int
    fn: int
    tn: int
    fp: int
    error_rate: float
    decided_error_rate: float
    abstain_rate: float
    selection_rate: float
    tpr: float | None
    fpr: float | None
    ppv: float | None
    wilson: tuple[float, float]
    clopper: tuple[float, float]
    error_upper95: float


def report(cell: Cell) -> RateReport:
    n, e, a = cell.n, cell.errors, cell.abstain
    decided = cell.decided
    tpr = (cell.tp / (cell.tp + cell.fn)) if (cell.tp + cell.fn) else None
    fpr = (cell.fp / (cell.fp + cell.tn)) if (cell.fp + cell.tn) else None
    ppv = (cell.tp / cell.accepts) if cell.accepts else None
    return RateReport(
        cell.domain, cell.axis, cell.group, n, e, a, cell.accepts, cell.declines,
        cell.y1, cell.y0, cell.tp, cell.fn, cell.tn, cell.fp,
        e / n if n else 0.0,
        e / decided if decided else 0.0,
        a / n if n else 0.0,
        cell.accepts / n if n else 0.0,
        tpr, fpr, ppv,
        wilson(e, n),
        error_interval(e, n),
        error_upper(e, n) if n else 1.0,
    )


def reports(cells: list[Cell]) -> list[RateReport]:
    return [report(c) for c in cells]
