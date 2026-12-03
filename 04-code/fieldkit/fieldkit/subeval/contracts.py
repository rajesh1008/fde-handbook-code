"""Evaluation-driven development: a subgroup contract is written before the build, and a release
fails if any named group misses its contract even when the aggregate passes.

Reuses fieldkit.evalfirst / fieldkit.acceptance for the (n, c) plan arithmetic.
"""
from __future__ import annotations
from dataclasses import dataclass
from .. import acceptance as acc
from ..evalfirst import EvalContract, contract_for
from .rates import claim_supported, report
from .world import Cell, named_groups


@dataclass(frozen=True)
class SubgroupContract:
    domain: str
    axis: str
    group: str
    target: float          # error rate the group is built to
    worse: float           # error rate the evaluation must reject
    n: int
    c: int
    pass_at_target: float
    pass_at_worse: float
    owner: str
    scorer: str
    min_n_claim: int       # n_to_show(target): below this, a zero-error claim is unsupported

    @property
    def key(self) -> str:
        return f"{self.domain}.{self.axis}.{self.group}"


def contract_for_group(domain: str, axis: str, group: str, target: float, worse: float,
                       owner: str, scorer: str, vendor_risk: float = 0.05,
                       customer_risk: float = 0.05) -> SubgroupContract:
    plan = acc.find_plan(1 - target, 1 - worse, vendor_risk, customer_risk)
    min_n = acc.zero_failure_n(1 - target)
    return SubgroupContract(domain, axis, group, target, worse, plan.n, plan.c,
                            acc.accept_prob(plan.n, plan.c, target),
                            acc.accept_prob(plan.n, plan.c, worse),
                            owner, scorer, min_n)


def lint(named: list[tuple[str, str, str]], contracts: list[SubgroupContract],
         cells: list[Cell] | None = None) -> list[str]:
    """Refuse a named group with no contract, a contract with no owner or scorer,
    or a claim on a cell whose n is below the zero-error demonstration size."""
    by = {c.key: c for c in contracts}
    out = []
    for domain, axis, group in named:
        key = f"{domain}.{axis}.{group}"
        if key not in by:
            out.append(f"{key}: named group with no evaluation contract")
    for c in contracts:
        if not c.owner:
            out.append(f"{c.key}: contract has no owner")
        if not c.scorer:
            out.append(f"{c.key}: contract has no scorer")
        if c.target >= c.worse:
            out.append(f"{c.key}: target must be stricter than the rate the plan rejects")
    if cells:
        cmap = {(x.domain, x.axis, x.group): x for x in cells}
        for c in contracts:
            cell = cmap.get((c.domain, c.axis, c.group))
            if cell is not None and cell.n < c.min_n_claim:
                out.append(f"{c.key}: n={cell.n} is below {c.min_n_claim} needed to show error at most {c.target:.2%} with zero errors")
    return out


@dataclass(frozen=True)
class GateResult:
    key: str
    n: int
    errors: int
    target: float
    passed: bool
    reason: str


def score_cell(cell: Cell, contract: SubgroupContract) -> GateResult:
    """A cell passes its contract only if the exact one-sided upper bound is at or below the target.

    A point rate at or below the target is not enough when n is small.
    """
    ok = claim_supported(cell.errors, cell.n, contract.target)
    r = report(cell)
    if cell.n < contract.min_n_claim and not ok:
        reason = (f"{cell.errors}/{cell.n} cannot support a {contract.target:.2%} claim "
                  f"(exact upper {r.error_upper95:.4f}; need n>={contract.min_n_claim} at zero errors)")
    elif ok:
        reason = f"{cell.errors}/{cell.n}, exact upper {r.error_upper95:.4f} <= {contract.target:.2%}"
    else:
        reason = f"{cell.errors}/{cell.n}, exact upper {r.error_upper95:.4f} > {contract.target:.2%}"
    return GateResult(contract.key, cell.n, cell.errors, contract.target, ok, reason)


def release_gate(cells: list[Cell], contracts: list[SubgroupContract]) -> dict:
    """The release fails if any subgroup contract fails, even when the overall cell passes."""
    by = {(c.domain, c.axis, c.group): c for c in contracts}
    results = []
    for cell in cells:
        c = by.get((cell.domain, cell.axis, cell.group))
        if c is None:
            continue
        results.append(score_cell(cell, c))
    overall = [g for g in results if g.key.endswith(".overall")]
    subs = [g for g in results if not g.key.endswith(".overall")]
    aggregate_pass = all(g.passed for g in overall) if overall else False
    all_sub_pass = all(g.passed for g in subs) if subs else False
    released = aggregate_pass and all_sub_pass
    return {
        "aggregate_pass": aggregate_pass,
        "subgroups_pass": all_sub_pass,
        "released": released,
        "results": results,
        "failed": [g.key for g in results if not g.passed],
    }


# Illustrative contracts used by the reference lab (targets are stand-ins, arithmetic is exact).
def solstice_contracts() -> list[SubgroupContract]:
    owner, scorer = "desk owner", "evaluation lead"
    specs = [
        ("insurance", "language", "en", 0.08, 0.15),
        ("insurance", "language", "es", 0.08, 0.15),
        ("insurance", "language", "overall", 0.08, 0.15),
        ("insurance", "region", "urban", 0.08, 0.15),
        ("insurance", "region", "rural", 0.08, 0.15),
        ("lending", "income_band", "high", 0.12, 0.20),
        ("lending", "income_band", "low", 0.12, 0.20),
        ("healthcare", "clinic", "A", 0.08, 0.15),
        ("healthcare", "clinic", "B", 0.08, 0.15),
        ("healthcare", "clinic", "C", 0.08, 0.15),
        ("healthcare", "language", "en", 0.08, 0.15),
        ("healthcare", "language", "other", 0.08, 0.15),
        ("employment", "job_family", "eng", 0.08, 0.15),
        ("employment", "job_family", "ops", 0.08, 0.15),
        ("employment", "job_family", "sales", 0.08, 0.15),
    ]
    return [contract_for_group(*s, owner, scorer) for s in specs]
