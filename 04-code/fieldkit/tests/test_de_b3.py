"""Tests for Backfill B3 (DE-029): data contracts, labeling ops, multilingual eval, DPO gate, energy."""
from fieldkit import b3_ops as b3


def test_data_contract_quarantines_breaking_producer():
    dc_bad, dc_good, *_ = b3.synthetic_b3_fixtures()
    r_bad = b3.validate_data_contract(dc_bad)
    r_good = b3.validate_data_contract(dc_good)
    assert r_bad["status"] == "QUARANTINE" and len(r_bad["violations"]) == 4
    assert r_good["status"] == "PASS" and r_good["violations"] == []


def test_labeling_and_multilingual_parity_gates():
    _, _, lb_bad, lb_good, loc_v1, loc_v2, _ = b3.synthetic_b3_fixtures()
    assert b3.audit_labeling_batch(lb_bad)["accepted"] is False
    assert b3.audit_labeling_batch(lb_good)["accepted"] is True
    g1 = b3.evaluate_multilingual_gate(loc_v1)
    g2 = b3.evaluate_multilingual_gate(loc_v2)
    # Weighted average looks deceptively high (>0.89) even though ja-JP and ar-AE fail badly!
    assert g1["weighted_average_accuracy"] > 0.89
    assert g1["gate_pass"] is False and len(g1["failures"]) >= 4
    assert g2["gate_pass"] is True and g2["failures"] == []


def test_preference_tuning_gate_and_inference_energy():
    *_, energy_profiles = b3.synthetic_b3_fixtures()
    deny = b3.preference_tuning_gate(True, 1200, False, False)
    allow = b3.preference_tuning_gate(False, 8000, True, True)
    assert deny["allow_preference_tuning"] is False and len(deny["reasons"]) == 4
    assert allow["allow_preference_tuning"] is True
    e_fp16, e_int8, e_lowc = [b3.compute_inference_energy(p) for p in energy_profiles]
    assert e_fp16["kwh_per_1k_decisions"] > 7.5
    assert e_int8["kwh_per_1k_decisions"] < 0.8
    assert e_lowc["annual_kg_co2e"] < e_int8["annual_kg_co2e"] * 0.3
