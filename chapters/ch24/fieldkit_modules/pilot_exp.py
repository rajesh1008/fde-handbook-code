"""fieldkit.pilot_exp (DE-026, Chapter 24): online experiments (A/B, cluster holdouts, interleaving),
reproducible Gap I evidence packs, and Chapter 18 human-review plan pilot attachment.

All fixtures belong to the labeled synthetic Cedarline Pilot Desk (case CP-2439, seed 24).
Zero engagement days added to Caldwell, Greystone, Pennant, or Harbourline.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

from fieldkit.security import is_person

CASE_ID = "CP-2439"
DESK_NAME = "Cedarline Pilot Desk (labeled synthetic, seed 24)"


@dataclass(frozen=True)
class ArmResult:
    name: str
    successes: int
    trials: int
    clusters: int
    icc: float = 0.0    # intra-cluster correlation


def _norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def ab_cluster_analysis(control: ArmResult, treatment: ArmResult, alpha: float = 0.05) -> dict:
    """Compare treatment vs control with cluster design-effect adjustment DEFF = 1 + (m - 1) * icc."""
    p0 = control.successes / control.trials
    p1 = treatment.successes / treatment.trials
    diff = p1 - p0

    m0 = control.trials / max(1, control.clusters)
    m1 = treatment.trials / max(1, treatment.clusters)
    deff0 = 1.0 + max(0.0, m0 - 1.0) * control.icc
    deff1 = 1.0 + max(0.0, m1 - 1.0) * treatment.icc

    se_naive = math.sqrt(p0 * (1 - p0) / control.trials + p1 * (1 - p1) / treatment.trials)
    se_clust = math.sqrt(deff0 * p0 * (1 - p0) / control.trials + deff1 * p1 * (1 - p1) / treatment.trials)

    z_naive = diff / se_naive if se_naive > 0 else 0.0
    z_clust = diff / se_clust if se_clust > 0 else 0.0
    p_naive = 2.0 * _norm_sf(abs(z_naive))
    p_clust = 2.0 * _norm_sf(abs(z_clust))

    z_crit = 1.96
    return {
        "control_rate": round(p0, 4),
        "treatment_rate": round(p1, 4),
        "lift": round(diff, 4),
        "deff_control": round(deff0, 3),
        "deff_treatment": round(deff1, 3),
        "naive_ci95": (round(diff - z_crit * se_naive, 4), round(diff + z_crit * se_naive, 4)),
        "cluster_ci95": (round(diff - z_crit * se_clust, 4), round(diff + z_crit * se_clust, 4)),
        "p_naive": round(p_naive, 5),
        "p_cluster": round(p_clust, 5),
        "naive_significant": p_naive < alpha,
        "cluster_significant": p_clust < alpha,
    }


def interleaving_preference(wins_new: int, wins_base: int, ties: int) -> dict:
    """Team-Draft Interleaving preference delta and exact two-sided binomial sign-test p-value."""
    decided = wins_new + wins_base
    if decided == 0:
        return {"delta": 0.0, "decided": 0, "ties": ties, "p_value": 1.0, "significant": False}
    delta = (wins_new - wins_base) / decided
    # Exact two-sided binomial tail for k = max(wins_new, wins_base) under p=0.5
    k = max(wins_new, wins_base)
    tail = sum(math.comb(decided, i) * (0.5 ** decided) for i in range(k, decided + 1))
    p_val = min(1.0, 2.0 * tail)
    return {
        "wins_new": wins_new,
        "wins_base": wins_base,
        "ties": ties,
        "decided": decided,
        "delta": round(delta, 4),
        "p_value": round(p_val, 5),
        "significant": p_val < 0.05,
    }


@dataclass(frozen=True)
class ReproEvidenceBundle:
    bundle_id: str
    git_commit: str
    model_pin: str                 # must not be 'latest' or empty
    prompt_sha256: str
    dataset_sha256: str
    eval_script_sha256: str
    seed: int | None
    signed_verdict: str
    reviewer_plan_attached: bool
    catch_trial_rate: float        # e.g. >= 0.05 from Ch 18
    override_audit_attached: bool
    assembled_by: str
    expected_bundle_digest: str = ""

    def compute_digest(self) -> str:
        payload = "|".join([
            self.bundle_id, self.git_commit, self.model_pin, self.prompt_sha256,
            self.dataset_sha256, self.eval_script_sha256, str(self.seed), self.signed_verdict,
        ])
        return hashlib.sha256(payload.encode()).hexdigest()[:16]


def verify_reproducible_pack(bundle: ReproEvidenceBundle) -> dict:
    """Verify Gap I reproducibility and Chapter 18 human-review plan attachment for a pilot evidence pack."""
    findings: list[tuple[str, str]] = []
    if len(bundle.git_commit.strip()) < 7:
        findings.append(("REP1_NO_GIT_PIN", "git_commit missing or unpinned"))
    if not bundle.model_pin.strip() or "latest" in bundle.model_pin.lower():
        findings.append(("REP2_UNPINNED_MODEL", f"model_pin '{bundle.model_pin}' uses floating alias or is empty"))
    for label, val in (
        ("prompt_sha256", bundle.prompt_sha256),
        ("dataset_sha256", bundle.dataset_sha256),
        ("eval_script_sha256", bundle.eval_script_sha256),
    ):
        if len(val.strip()) < 12:
            findings.append(("REP3_MISSING_HASH", f"{label} is missing or truncated"))
    if bundle.seed is None:
        findings.append(("REP4_NO_SEED", "random seed is not recorded"))
    if not is_person(bundle.assembled_by):
        findings.append(("REP5_UNNAMED_ASSEMBLER", "bundle assembler must be a named individual"))
    if not bundle.reviewer_plan_attached:
        findings.append(("REP6_NO_REVIEW_PLAN", "Chapter 18 human-review plan not attached as pilot evidence"))
    if bundle.catch_trial_rate < 0.05:
        findings.append(("REP7_LOW_CATCH_TRIALS", f"catch_trial_rate {bundle.catch_trial_rate:.1%} below 5.0% vigilance floor"))
    if not bundle.override_audit_attached:
        findings.append(("REP8_NO_OVERRIDE_AUDIT", "human override audit log missing from pilot pack"))

    actual = bundle.compute_digest()
    if bundle.expected_bundle_digest and actual != bundle.expected_bundle_digest:
        findings.append(("REP9_DIGEST_MISMATCH", f"computed {actual} != expected {bundle.expected_bundle_digest}"))

    return {
        "bundle_id": bundle.bundle_id,
        "computed_digest": actual,
        "finding_count": len(findings),
        "findings": findings,
        "pass": len(findings) == 0,
    }


def synthetic_pilot_fixtures():
    """Labeled synthetic Cedarline Pilot Desk (case CP-2439, seed 24)."""
    # 12 clinics per arm, 50 cases/clinic = 600 cases/arm, ICC = 0.06 -> DEFF = 3.94!
    # Naive test calls +4.5pp lift significant (p=0.015), cluster-adjusted test reveals p=0.22 (NOT shown!)
    ctrl = ArmResult("Control (human baseline)", 492, 600, clusters=12, icc=0.06)   # 82.0%
    trt = ArmResult("Treatment (AI-assisted)", 519, 600, clusters=12, icc=0.06)    # 86.5%
    interleave = (74, 46, 30)  # 150 paired queries: 74 new wins, 46 base wins, 30 ties -> delta +0.2333, p=0.0135

    bad_pack = ReproEvidenceBundle(
        "CP-2439-PK-v1", "dev", "gpt-prod-latest", "", "abc", "def", None,
        "PASS", False, 0.01, False, "Pilot Team", "deadbeef00001111"
    )
    good_tmp = ReproEvidenceBundle(
        "CP-2439-PK-v2", "459f781a", "clinical-8b@sha256:98ab12cd",
        "112233445566aabb", "77889900aabbccdd", "eeff001122334455", 24,
        "PASSED_WITH_CONDITIONS", True, 0.08, True, "Claire Osei",
    )
    good_pack = ReproEvidenceBundle(
        good_tmp.bundle_id, good_tmp.git_commit, good_tmp.model_pin,
        good_tmp.prompt_sha256, good_tmp.dataset_sha256, good_tmp.eval_script_sha256,
        good_tmp.seed, good_tmp.signed_verdict, good_tmp.reviewer_plan_attached,
        good_tmp.catch_trial_rate, good_tmp.override_audit_attached, good_tmp.assembled_by,
        expected_bundle_digest=good_tmp.compute_digest(),
    )
    return ctrl, trt, interleave, bad_pack, good_pack
