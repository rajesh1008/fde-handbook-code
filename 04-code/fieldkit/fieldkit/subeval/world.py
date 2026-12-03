"""Solstice Decision Desk (labeled synthetic, seed 15, case SD-1507).

Four domain slices with designed integer counts. Not a Caldwell, Pennant, Greystone,
Northline or Meridian event, and not a published benchmark.
"""
from __future__ import annotations
from dataclasses import dataclass

SEED = 15
CASE = "SD-1507"
DESK = "Solstice Decision Desk"
NOTE = (
    "Labeled synthetic desk (Solstice Decision Desk, case SD-1507, seed 15). "
    "Not a Caldwell, Pennant, Greystone, Northline or Meridian event, and not a published benchmark."
)


@dataclass(frozen=True)
class Cell:
    """One subgroup's designed confusion counts.

    y=1 is the favorable ground truth (should indemnify, should approve, should refer, should screen in).
    Abstention is a third action, not an error and not a selection.
    """
    domain: str
    axis: str
    group: str
    tp: int
    fn: int
    tn: int
    fp: int
    abstain_pos: int
    abstain_neg: int

    def __post_init__(self) -> None:
        assert min(self.tp, self.fn, self.tn, self.fp, self.abstain_pos, self.abstain_neg) >= 0

    @property
    def n(self) -> int:
        return self.tp + self.fn + self.tn + self.fp + self.abstain_pos + self.abstain_neg

    @property
    def y1(self) -> int:
        return self.tp + self.fn + self.abstain_pos

    @property
    def y0(self) -> int:
        return self.tn + self.fp + self.abstain_neg

    @property
    def errors(self) -> int:
        return self.fn + self.fp

    @property
    def abstain(self) -> int:
        return self.abstain_pos + self.abstain_neg

    @property
    def decided(self) -> int:
        return self.n - self.abstain

    @property
    def accepts(self) -> int:
        return self.tp + self.fp

    @property
    def declines(self) -> int:
        return self.tn + self.fn


def _add(cells: list[Cell]) -> Cell:
    a = cells[0]
    return Cell(
        a.domain, a.axis, "overall",
        sum(c.tp for c in cells), sum(c.fn for c in cells),
        sum(c.tn for c in cells), sum(c.fp for c in cells),
        sum(c.abstain_pos for c in cells), sum(c.abstain_neg for c in cells),
    )


def insurance_language(week: int = 0) -> list[Cell]:
    """week 0 is the baseline; week 8 is after a Spanish-form change (es FN and FP rise, en unchanged)."""
    en = Cell("insurance", "language", "en", tp=372, fn=12, tn=256, fp=20, abstain_pos=16, abstain_neg=4)
    if week <= 0:
        es = Cell("insurance", "language", "es", tp=58, fn=10, tn=36, fp=6, abstain_pos=4, abstain_neg=6)
    else:
        # +18 errors: +12 FN, +6 FP, taken from TP and TN
        es = Cell("insurance", "language", "es", tp=46, fn=22, tn=30, fp=12, abstain_pos=4, abstain_neg=6)
    return [en, es, _add([en, es])]


def insurance_region() -> list[Cell]:
    urban = Cell("insurance", "region", "urban", tp=300, fn=10, tn=200, fp=14, abstain_pos=12, abstain_neg=4)
    rural = Cell("insurance", "region", "rural", tp=130, fn=12, tn=92, fp=12, abstain_pos=8, abstain_neg=6)
    return [urban, rural, _add([urban, rural])]


def lending_income() -> list[Cell]:
    """Same TPR (0.90) and FPR (0.10); different prevalence, so PPV and selection rates differ."""
    high = Cell("lending", "income_band", "high", tp=432, fn=48, tn=108, fp=12, abstain_pos=0, abstain_neg=0)
    low = Cell("lending", "income_band", "low", tp=180, fn=20, tn=180, fp=20, abstain_pos=0, abstain_neg=0)
    return [high, low, _add([high, low])]


def healthcare_clinic() -> list[Cell]:
    a = Cell("healthcare", "clinic", "A", tp=220, fn=8, tn=148, fp=12, abstain_pos=8, abstain_neg=4)
    b = Cell("healthcare", "clinic", "B", tp=96, fn=6, tn=58, fp=6, abstain_pos=10, abstain_neg=6)
    c = Cell("healthcare", "clinic", "C", tp=8, fn=2, tn=5, fp=1, abstain_pos=1, abstain_neg=1)
    return [a, b, c, _add([a, b, c])]


def healthcare_language() -> list[Cell]:
    """other-language notes are under-abstained and over-errored (overconfident routing)."""
    # Designed so the overall counts match healthcare_clinic (same 600-visit desk, second cut).
    en = Cell("healthcare", "language", "en", tp=276, fn=8, tn=181, fp=9, abstain_pos=13, abstain_neg=13)
    other = Cell("healthcare", "language", "other", tp=50, fn=10, tn=28, fp=8, abstain_pos=2, abstain_neg=2)
    return [en, other, _add([en, other])]


def employment_family() -> list[Cell]:
    eng = Cell("employment", "job_family", "eng", tp=140, fn=6, tn=72, fp=6, abstain_pos=16, abstain_neg=10)
    ops = Cell("employment", "job_family", "ops", tp=70, fn=10, tn=40, fp=8, abstain_pos=12, abstain_neg=10)
    sales = Cell("employment", "job_family", "sales", tp=48, fn=4, tn=28, fp=4, abstain_pos=10, abstain_neg=6)
    return [eng, ops, sales, _add([eng, ops, sales])]


# Contestability designed counts (employment declines).
# path_ok / missing_path must sum to declines in the corresponding cell.
CONTEST = {
    "eng": dict(declines=78, path_ok=78, missing_path=0, filed=40, overturned=4, median_days=9),
    "ops": dict(declines=50, path_ok=50, missing_path=0, filed=40, overturned=14, median_days=21),
    "sales": dict(declines=32, path_ok=24, missing_path=8, filed=18, overturned=5, median_days=16),
}


def all_baseline_axes() -> dict[str, list[Cell]]:
    return {
        "insurance.language": insurance_language(0),
        "insurance.region": insurance_region(),
        "lending.income_band": lending_income(),
        "healthcare.clinic": healthcare_clinic(),
        "healthcare.language": healthcare_language(),
        "employment.job_family": employment_family(),
    }


def named_groups() -> list[tuple[str, str, str]]:
    """(domain, axis, group) for every non-overall cell. Each needs a contract under eval-driven development."""
    out = []
    for key, cells in all_baseline_axes().items():
        domain, axis = key.split(".", 1)
        for c in cells:
            if c.group != "overall":
                out.append((domain, axis, c.group))
    return out
