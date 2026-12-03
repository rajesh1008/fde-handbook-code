"""Tests for fieldkit.first_week (Definitive Edition, Chapter 3)."""
import pytest
from fieldkit.first_week import Task, Action, cpm, simulate, p_by, lint_actions, six_questions, QUESTIONS


def net():
    return [Task("a", "A", "x", (2, 2, 2)), Task("b", "B", "y", (5, 5, 5), not_before=3),
            Task("c", "C", "z", (1, 1, 1), ("a", "b"))]


def test_cpm_forward_backward_and_slack():
    r = cpm(net())
    assert r["es"] == {"a": 1, "b": 3, "c": 8} and r["finish"] == 9
    assert r["slack"]["a"] == 5 and r["slack"]["b"] == 0 and r["critical"] == ["b", "c"]


def test_not_before_binds_even_without_dependencies():
    r = cpm([Task("a", "A", "x", (1, 1, 1), not_before=10)])
    assert r["es"]["a"] == 10 and r["finish"] == 11


def test_duration_override_moves_the_critical_path():
    r = cpm(net(), {"a": 9})
    assert r["critical"] == ["a", "c"] and r["finish"] == 11


def test_cycle_unknown_dep_and_duplicate_rejected():
    with pytest.raises(ValueError):
        cpm([Task("a", "A", "x", (1, 1, 1), ("b",)), Task("b", "B", "x", (1, 1, 1), ("a",))])
    with pytest.raises(ValueError):
        cpm([Task("a", "A", "x", (1, 1, 1), ("q",))])
    with pytest.raises(ValueError):
        cpm([Task("a", "A", "x", (1, 1, 1)), Task("a", "A", "x", (1, 1, 1))])


def test_task_needs_owner_and_ordered_duration():
    with pytest.raises(ValueError):
        Task("a", "A", "", (1, 1, 1))
    with pytest.raises(ValueError):
        Task("a", "A", "x", (3, 2, 4))


def test_simulation_fixed_durations_is_deterministic():
    s = simulate(net(), draws=200, seed=1)
    assert s["quantiles"][0.5] == 9 and s["mean"] == 9
    assert s["criticality"]["b"] == 1.0 and s["criticality"]["a"] == 0.0


def test_simulation_seeded_and_bounded():
    ts = [Task("a", "A", "x", (1, 3, 9)), Task("b", "B", "x", (2, 2, 2), ("a",))]
    s1, s2 = simulate(ts, draws=2000, seed=3), simulate(ts, draws=2000, seed=3)
    assert s1["quantiles"] == s2["quantiles"]
    assert 4 <= min(s1["finishes"]) and max(s1["finishes"]) <= 12
    assert p_by(s1["finishes"], 12) == 1.0 and p_by(s1["finishes"], 3.9) == 0.0


def act(**kw):
    base = dict(name="n", system="s", cls="read", environment="customer sandbox", identity="svc", identity_owner="customer",
                logs_to="gateway", logs_visible_to_customer=True)
    base.update(kw); return Action(**base)


def test_clean_read_has_no_findings():
    assert lint_actions([act()]) == []


def test_vendor_identity_hidden_logs_and_laptop_are_findings():
    rules = {r for _, r, _ in lint_actions([act(identity_owner="vendor", logs_visible_to_customer=False,
                                                    environment="vendor laptop")])}
    assert rules == {"identity", "logs", "environment"}


def test_write_needs_approver_stop_and_undo():
    rules = {r for _, r, _ in lint_actions([act(cls="reversible write")])}
    assert rules == {"approval", "stop", "undo"}
    assert lint_actions([act(cls="reversible write", approver="p", stop_owner="q", undo="void")]) == []


def test_irreversible_unattended_and_production_in_week_one():
    rules = {r for _, r, _ in lint_actions([act(cls="irreversible", approver="p", stop_owner="q", unattended=True,
                                                environment="production")])}
    assert rules == {"unattended", "too early"}
    assert "too early" not in {r for _, r, _ in lint_actions([act(cls="irreversible", approver="p", stop_owner="q",
                                                                   environment="production")], week=6)}


def test_unknown_class_rejected_and_six_questions_answered():
    with pytest.raises(ValueError):
        act(cls="write")
    qa = six_questions(act(cls="draft", stop_owner="Anne"))
    assert [q for q, _ in qa] == list(QUESTIONS) and qa[3][1].startswith("nothing until") and qa[5][1] == "Anne"
    assert six_questions(act(cls="reversible write"))[4][1] == "NOT STATED"
