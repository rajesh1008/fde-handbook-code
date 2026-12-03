"""fieldkit.subeval (Definitive Edition, Chapter 15): subgroup analysis and evaluation-driven development.

Solstice Decision Desk is a labeled synthetic lab (case SD-1507, seed 15) with four domain slices:
insurance, lending, healthcare and employment. It is not a Caldwell, Pennant, Greystone, Northline or
Meridian event, and not a published benchmark.

The arithmetic reuses fieldkit.acceptance (Clopper-Pearson intervals and (n, c) plans) and the Wilson
interval already used in fieldkit.routing. Targets are stand-ins; designed counts and the interval
arithmetic are exact.
"""
from __future__ import annotations

from .world import (
    SEED, CASE, DESK, NOTE, Cell, CONTEST,
    insurance_language, insurance_region, lending_income,
    healthcare_clinic, healthcare_language, employment_family,
    all_baseline_axes, named_groups,
)
from .rates import wilson, error_interval, error_upper, claim_supported, n_to_show, report, reports, RateReport
from .fairness import pairwise_gaps, axis_gaps, lending_impossibility, Impossibility, Gap
from .drift import alarm, insurance_week8, DriftAlarm
from .contest import lint_record, lint_employment, employment_stats, ContestRecord, ContestStats
from .contracts import (
    SubgroupContract, contract_for_group, lint, score_cell, release_gate, solstice_contracts,
)

SUBEVAL_VERSION = "1.0"


def _cell_dict(c: Cell) -> dict:
    r = report(c)
    return dict(
        group=c.group, n=c.n, errors=c.errors, abstain=c.abstain, accepts=c.accepts, declines=c.declines,
        y1=c.y1, y0=c.y0, tp=c.tp, fn=c.fn, tn=c.tn, fp=c.fp,
        error_rate=round(r.error_rate, 6), decided_error_rate=round(r.decided_error_rate, 6),
        abstain_rate=round(r.abstain_rate, 6), selection_rate=round(r.selection_rate, 6),
        tpr=None if r.tpr is None else round(r.tpr, 6),
        fpr=None if r.fpr is None else round(r.fpr, 6),
        ppv=None if r.ppv is None else round(r.ppv, 6),
        wilson=(round(r.wilson[0], 6), round(r.wilson[1], 6)),
        clopper=(round(r.clopper[0], 6), round(r.clopper[1], 6)),
        error_upper95=round(r.error_upper95, 6),
        claim_at_8pct=claim_supported(c.errors, c.n, 0.08),
    )


def run_lab() -> dict:
    axes = all_baseline_axes()
    week0 = insurance_language(0)
    week8 = insurance_language(8)
    drift = insurance_week8()
    imp = lending_impossibility()
    contracts = solstice_contracts()
    # lint: drop the es contract to show the refusal, and a complete lint on the full set
    missing_es = [c for c in contracts if c.key != "insurance.language.es"]
    lint_missing = lint(named_groups(), missing_es)
    lint_full = lint(named_groups(), contracts, [c for cells in axes.values() for c in cells if c.group != "overall"])
    gate_week0 = release_gate(week0, [c for c in contracts if c.domain == "insurance" and c.axis == "language"])
    gate_week8 = release_gate(week8, [c for c in contracts if c.domain == "insurance" and c.axis == "language"])
    gate_clinic = release_gate(healthcare_clinic(), [c for c in contracts if c.domain == "healthcare" and c.axis == "clinic"])
    clinic_c = next(c for c in healthcare_clinic() if c.group == "C")
    contests = employment_stats()
    n_show_8 = n_to_show(0.08)
    es0 = next(c for c in week0 if c.group == "es")
    es8 = next(c for c in week8 if c.group == "es")
    ov0 = next(c for c in week0 if c.group == "overall")
    ov8 = next(c for c in week8 if c.group == "overall")
    # a contract for clinic C used to illustrate an undersized claim
    c_contract = next(c for c in contracts if c.key == "healthcare.clinic.C")

    return {
        "seed": SEED,
        "case": CASE,
        "desk": DESK,
        "note": NOTE,
        "version": SUBEVAL_VERSION,
        "slices": {k: [_cell_dict(c) for c in cells] for k, cells in axes.items()},
        "week8_insurance_language": [_cell_dict(c) for c in week8],
        "drift": {g: dict(group=a.group, n=a.n, errors_baseline=a.errors_baseline, errors_current=a.errors_current,
                          rate_baseline=round(a.rate_baseline, 6), rate_current=round(a.rate_current, 6),
                          delta=round(a.delta, 6), alarm=a.alarm, reason=a.reason)
                  for g, a in drift.items()},
        "impossibility": dict(
            prevalence_high=imp.prevalence_high, prevalence_low=imp.prevalence_low,
            tpr_high=imp.tpr_high, tpr_low=imp.tpr_low, fpr_high=imp.fpr_high, fpr_low=imp.fpr_low,
            ppv_high=imp.ppv_high, ppv_low=imp.ppv_low,
            tpr_equal=imp.tpr_equal, fpr_equal=imp.fpr_equal, ppv_equal=imp.ppv_equal,
            can_have_all_three=imp.can_have_all_three,
        ),
        "n_to_show_8pct": n_show_8,
        "clinic_C": dict(**_cell_dict(clinic_c), min_n_for_8pct=n_show_8, contract_n=c_contract.n, contract_c=c_contract.c),
        "lint_missing_es_contract": lint_missing,
        "lint_full": lint_full,
        "gate_week0": {k: (v if k != "results" else [g.__dict__ for g in v]) for k, v in gate_week0.items()},
        "gate_week8": {k: (v if k != "results" else [g.__dict__ for g in v]) for k, v in gate_week8.items()},
        "gate_clinic": {k: (v if k != "results" else [g.__dict__ for g in v]) for k, v in gate_clinic.items()},
        "contest": [s.__dict__ for s in contests],
        "contest_lint": lint_employment(),
        "insurance_es_week0": _cell_dict(es0),
        "insurance_es_week8": _cell_dict(es8),
        "insurance_overall_week0": _cell_dict(ov0),
        "insurance_overall_week8": _cell_dict(ov8),
        "contracts": [dict(key=c.key, target=c.target, worse=c.worse, n=c.n, c=c.c,
                           pass_at_target=round(c.pass_at_target, 6), pass_at_worse=round(c.pass_at_worse, 6),
                           min_n_claim=c.min_n_claim, owner=c.owner, scorer=c.scorer)
                      for c in contracts],
    }


def format_report(lab: dict | None = None) -> str:
    lab = lab or run_lab()
    lines = [
        f"{lab['desk']}, case {lab['case']}, seed {lab['seed']} (fieldkit.subeval {lab['version']})",
        lab["note"],
        "",
        "Insurance, language, week 0:",
    ]
    for row in lab["slices"]["insurance.language"]:
        lines.append(
            f"  {row['group']}: {row['errors']}/{row['n']} error ({row['error_rate']:.2%}), "
            f"abstain {row['abstain']}/{row['n']} ({row['abstain_rate']:.2%}), "
            f"Wilson [{row['wilson'][0]:.2%}, {row['wilson'][1]:.2%}], "
            f"exact upper {row['error_upper95']:.2%}, claim at 8%={row['claim_at_8pct']}"
        )
    lines.append("Insurance, language, week 8 (Spanish-form change):")
    for row in lab["week8_insurance_language"]:
        d = lab["drift"][row["group"]]
        lines.append(
            f"  {row['group']}: {row['errors']}/{row['n']} error ({row['error_rate']:.2%}), "
            f"delta {d['delta']:+.2%}, alarm={d['alarm']} ({d['reason']})"
        )
    lines.append(
        f"Release gate, insurance language: week 0 released={lab['gate_week0']['released']} "
        f"(aggregate {lab['gate_week0']['aggregate_pass']}, subgroups {lab['gate_week0']['subgroups_pass']}); "
        f"week 8 released={lab['gate_week8']['released']} failed={lab['gate_week8']['failed']}"
    )
    imp = lab["impossibility"]
    lines += [
        "",
        "Lending, income_band (same TPR and FPR, different prevalence and PPV):",
        f"  prevalence high {imp['prevalence_high']:.2%}, low {imp['prevalence_low']:.2%}",
        f"  TPR {imp['tpr_high']:.4f} vs {imp['tpr_low']:.4f} (equal={imp['tpr_equal']}); "
        f"FPR {imp['fpr_high']:.4f} vs {imp['fpr_low']:.4f} (equal={imp['fpr_equal']}); "
        f"PPV {imp['ppv_high']:.4f} vs {imp['ppv_low']:.4f} (equal={imp['ppv_equal']})",
        f"  can have equal TPR, FPR and PPV together: {imp['can_have_all_three']}",
    ]
    lines.append("Healthcare, clinic:")
    for row in lab["slices"]["healthcare.clinic"]:
        lines.append(
            f"  {row['group']}: {row['errors']}/{row['n']} error ({row['error_rate']:.2%}), "
            f"exact upper {row['error_upper95']:.2%}, claim at 8%={row['claim_at_8pct']}"
        )
    c = lab["clinic_C"]
    lines.append(
        f"  clinic C cannot support an 8% claim at n={c['n']}: need {c['min_n_for_8pct']} documents with zero errors; "
        f"an 8% plan is n={c['contract_n']}, c={c['contract_c']}."
    )
    lines.append("Healthcare, language (under-abstention on other-language notes):")
    for row in lab["slices"]["healthcare.language"]:
        lines.append(
            f"  {row['group']}: error {row['errors']}/{row['n']} ({row['error_rate']:.2%}), "
            f"abstain {row['abstain']}/{row['n']} ({row['abstain_rate']:.2%})"
        )
    lines.append("Employment, job_family and contestability:")
    for row in lab["slices"]["employment.job_family"]:
        lines.append(f"  {row['group']}: error {row['errors']}/{row['n']} ({row['error_rate']:.2%}), declines {row['declines']}")
    for s in lab["contest"]:
        lines.append(
            f"  contest {s['group']}: {s['overturned']}/{s['filed']} overturned ({s['overturn_rate']:.2%}), "
            f"median {s['median_days']} days, missing path {s['missing_path']}/{s['declines']}"
        )
    lines.append("Contest lint: " + ("; ".join(lab["contest_lint"]) or "clean"))
    miss = [x for x in lab["lint_missing_es_contract"] if x.endswith("no evaluation contract")]
    lines += [
        "",
        "Eval-driven lint (es contract dropped): " + ("; ".join(miss) or "clean"),
        "Eval-driven lint (full contracts, including undersized clinic C): " + ("; ".join(lab["lint_full"]) or "clean"),
        f"Documents with zero errors needed to show error at most 8%: {lab['n_to_show_8pct']}",
    ]
    return "\n".join(lines) + "\n"


def assemble() -> dict:
    return run_lab()
