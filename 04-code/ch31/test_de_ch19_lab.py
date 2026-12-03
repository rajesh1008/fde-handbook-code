"""DE-019 lab tests: trajectories of the Chapter 31 agent stand-in on the workshop replay set (labeled synthetic)."""
import pytest
import _paths  # noqa: F401
import de_workshop as L
from fieldkit.workshop import contract as C, replay as RP

TJ = L.trajectory()


def test_replay_set_has_no_engagement_day():
    docs = L.replay_docs()
    assert len(docs) == 200 and all(d.day == 0 for d in docs) and sum(1 for d in docs if d.rotated) == 10


def test_rc1_paths_all_right():
    r = TJ["releases"]["rc-1"]
    assert r["cells"]["outcome right, path right"] == 200 and r["rules"] == {}


def test_prefix_build_breaks_gate_and_exit():
    r = TJ["releases"]["pre-fix (no orientation, no gate)"]
    assert r["cells"]["outcome wrong, path wrong"] == 10 and r["rules"] == {"T2": 10, "T8": 10}


def test_reask_right_outcome_wrong_path():
    r = TJ["releases"]["rc-1 + re-ask on review"]
    assert r["cells"]["outcome right, path wrong"] == r["rules"]["T4"] == 192
    assert r["dollars"] > TJ["releases"]["rc-1"]["dollars"]


def test_planner_pass_hat_k_falls_while_pass_at_k_rises():
    p = TJ["planner"]
    assert p[1]["path_pass_hat"] > p[4]["path_pass_hat"] > p[8]["path_pass_hat"]
    assert p[8]["path_pass_at"] >= p[1]["path_pass_at"]
    assert all(v["outcome_pass_hat"] == 1.0 for v in p.values())


def test_examples():
    ex = TJ["example"]
    assert {r for r, _ in ex["pre-fix"][2]} == {"T2", "T8"} and ex["rc-1"][2] == []
    assert {r for r, _ in ex["re-ask"][2]} == {"T4"}


def test_reports_render():
    assert "DECLARED BUMP TOO SMALL" in L.fmt_contract()[0]
    assert "path pass^k" in L.fmt_trajectory(TJ)
    assert "revised register: 0 findings" in L.fmt_review(0.07)[0]


def test_export_against_jsonschema_if_installed():
    js = pytest.importorskip("jsonschema")
    sch = C.to_json_schema(C.c11_v1())
    v = js.Draft202012Validator(sch, format_checker=js.Draft202012Validator.FORMAT_CHECKER)
    t = RP.truth(1)
    assert not list(v.iter_errors(t))
    bad = dict(t, loss_type="storm")
    assert list(v.iter_errors(bad))
