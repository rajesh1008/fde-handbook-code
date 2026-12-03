"""DE-019 tests for fieldkit.workshop (labeled synthetic replay sets, case WS-1931, seed 19)."""
import json
import pytest
from fieldkit.workshop import contract as C, replay as RP, trajectory as T, desk as D, world as W

V1 = C.c11_v1()


def good():
    return RP.truth(3) if RP.truth(3)["loss_type"] != "water" else RP.truth(4)


def water():
    i = next(i for i in range(50) if RP.truth(i)["loss_type"] == "water")
    return RP.truth(i)


def test_labeled_synthetic():
    assert W.SEED == 19 and W.CASE == "WS-1931"
    assert "Labeled synthetic" in W.NOTE and "not a new engagement event" in W.NOTE and "Not Caldwell data" in W.NOTE


def test_export_is_2020_12_and_closed():
    s = C.to_json_schema(V1)
    assert s["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert s["additionalProperties"] is False and "citations" in s["required"]
    assert s["properties"]["loss_date"]["format"] == "date"
    assert s["if"] == {"properties": {"loss_type": {"const": "water"}}, "required": ["loss_type"]}
    assert s["then"] == {"required": ["cause_code"]}
    json.dumps(s)


def test_valid_records_pass():
    assert C.check(good(), V1) == [] and C.check(water(), V1) == []


@pytest.mark.parametrize("mut,kw,ptr", [
    (lambda r: r.pop("loss_location"), "required", "/"),
    (lambda r: r.update(adjuster_note="x"), "additionalProperties", "/adjuster_note"),
    (lambda r: r.update(loss_type="storm"), "enum", "/loss_type"),
    (lambda r: r.update(loss_date="04/05/2026"), "format", "/loss_date"),
    (lambda r: r.update(loss_date="2026-02-30"), "format", "/loss_date"),
    (lambda r: r.update(claimant_name="x" * 31), "maxLength", "/claimant_name"),
    (lambda r: r.update(injury_reported=True), "type", "/injury_reported"),
    (lambda r: r.update(policy_number="HO-12-3"), "pattern", "/policy_number"),
    (lambda r: r["citations"].update(loss_type="see attached"), "pattern", "/citations/loss_type"),
])
def test_each_keyword_reports_a_pointer(mut, kw, ptr):
    r = good(); mut(r)
    errs = C.check(r, V1)
    assert (ptr, kw) in [(p, k) for p, k, _ in errs]


def test_format_is_annotation_unless_asserted():
    sch = {"type": "string", "format": "date"}
    assert C.validate("04/05/2026", sch, assert_format=False) == []
    assert C.validate("04/05/2026", sch)[0][1] == "format"


def test_leap_day():
    assert C._full_date("2028-02-29") and not C._full_date("2026-02-29") and not C._full_date("2026-13-01")


def test_conditional_cause_code_and_its_citation():
    r = water(); r.pop("cause_code"); r["citations"].pop("cause_code")
    assert ("/", "required") in [(p, k) for p, k, _ in C.check(r, V1)]
    r = water(); r["citations"].pop("cause_code")
    assert ("/citations/cause_code", "required") in [(p, k) for p, k, _ in C.check(r, V1)]


def test_parse_strict_refuses_prose_and_truncation():
    assert RP.parse_strict("Here it is: {}")[0] is None
    assert RP.parse_strict('{"a": 1')[1][0][1] == "parse"
    assert RP.parse_strict("[1]")[1][0][1] == "type"


def test_replay_counts():
    r = RP.run()
    assert r["n"] == 2000 and r["defective"] == sum(n for _, n, _ in W.DEFECTS) == 184
    assert r["strict"] == {"valid first pass": 1816, "valid after one repair (to review band)": 140,
                           "routed after one repair": 34, "routed: contract says a person": 10}
    assert len(r["strict_wrong"]) == sum(w for _, w, _ in W.REPAIR.values()) == 12
    assert r["lenient"]["accepted with a wrong value"] == 85 and r["lenient"]["routed: could not parse"] == 12
    assert r["lenient"]["accepted, value without a page citation"] == 18
    assert r["by_class"]["claimant name over 30 characters"] == {"routed: contract says a person": 10}


def test_repair_counts_add_up():
    for name, n, _ in W.DEFECTS:
        assert sum(W.REPAIR[name]) == n


def test_compatibility_and_semver():
    ch = C.diff(V1, C.c11_v1_1())
    assert C.required_bump(ch) == "minor" and C.declared_bump("1.0.0", "1.1.0") == "minor"
    hit = C.consumer_impact(ch, V1)
    assert hit["claims-core intake draft"] and not hit["router v1.1"]
    ch2 = C.diff(V1, C.c11_v1_2_proposed())
    kinds = {(f, cl) for f, _, cl in ch2}
    assert ("loss_location", "breaking") in kinds and ("claimant_name", "breaking") in kinds
    assert ("loss_type", "breaking") in kinds
    assert C.required_bump(ch2) == "major" and C.declared_bump("1.0.0", "1.2.0") == "minor"
    assert C.declared_bump("1.2.0", "2.0.0") == "major"


def test_estimators():
    assert T.pass_hat_k(8, 8, 8) == 1.0 and T.pass_hat_k(8, 7, 8) == 0.0
    assert T.pass_hat_k(8, 4, 2) == pytest.approx(6 / 28)
    assert T.pass_at_k(8, 1, 8) == 1.0 and T.pass_at_k(8, 0, 3) == 0.0
    assert T.pass_at_k(8, 4, 2) == pytest.approx(1 - 6 / 28)
    assert T.mean_over_tasks([(4, 4), (4, 2)], 2) == pytest.approx((1 + 1 / 6) / 2)
    with pytest.raises(ValueError):
        T.pass_hat_k(2, 1, 3)


SPEC = T.Spec(start="A", model_steps={"M1", "M2"}, order=[("A", "M1"), ("M1", "M2")], max_model_calls=2,
              terminals={"END", "gate"}, exits=[("bad input", lambda tr, f: f.get("bad"), "gate", "G")])


def ev(*steps):
    return [(s, "x", "gateway -> m" if s.startswith("M") else "svc", "ok") for s in steps]


def test_trajectory_rules():
    assert T.check(ev("A", "M1", "M2", "END"), SPEC, {}) == []
    rules = lambda tr, f={}: {r for r, _ in T.check(tr, SPEC, f)}
    assert "T1" in rules(ev("M1", "A", "END"))
    assert "T3" in rules(ev("A", "M2", "M1", "END"))
    assert "T4" in rules(ev("A", "M1", "M1", "M2", "END"))
    assert "T6" in rules(ev("A", "M1", "END", "M2"))
    tr = ev("A", "M1", "END"); tr[1] = ("M1", "x", "direct", "ok")
    assert "T7" in rules(tr)
    assert {"T2", "T8"} <= rules(ev("A", "M1", "END"), {"legibility": 0.2, "bad": True})
    assert "T2" in rules([("A", "x", "svc", "ok"), ("gate", "r", "G", "stop"), ("M1", "x", "gateway", "ok")])
    shadow = ev("A", "M1", "END") + [("C12", "d", "svc", "executed, verified")]
    s2 = T.Spec(**{**SPEC.__dict__, "terminals": {"C12"}})
    assert "T5" in {r for r, _ in T.check(shadow, s2, {"mode": "shadow"})}


def test_two_by_two():
    c = T.two_by_two([(True, True), (True, False), (False, False)])
    assert c["outcome right, path wrong"] == 1 and sum(c.values()) == 3


def test_desk_register_and_plan():
    r = D.run(0.07)
    assert {x[1] for x in r["draft_findings"]} == {"R3", "R4", "R5", "R6", "R7", "R8"}
    assert r["revised_findings"] == [] and r["a11y_revised"] == [] and r["plan_revised"] == []
    assert len(r["a11y_draft"]) == 6 and len(r["plan_draft"]) == 8
    assert r["volumes"]["without"]["review"] == pytest.approx(71.4)
    assert r["volumes"]["with_repairs"]["review"] == pytest.approx(71.4 + 0.07 * 241)
    assert r["volumes"]["in_scope"]["docs"] == pytest.approx(11244 / 21)
    assert r["volumes"]["in_scope"]["review"] == pytest.approx(11244 / 21 * (714 / 2410 + 0.07))
    assert r["handle"] == pytest.approx(1.2) and W.HANDLE["escalate"] == 4.0
    assert max(x["c"] for x in r["staffing_in_scope"]) == 1
    assert r["needed"] == [1] * 10 and r["scheduled"] == [2] * 10
    assert all(x["p_wait_gt_t"] <= W.WAIT_TARGET and x["util"] <= W.MAX_UTIL for x in r["staffing_plan"])
    assert abs(sum(W.PROFILE) - 1) < 1e-9 and r["catch_n"] == 62
