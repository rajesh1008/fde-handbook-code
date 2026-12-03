"""Tests for the Definitive Edition Chapter 7 evaluation-first lab (de_eval_first.py)."""
import _path  # noqa: F401
import importlib


def _lab():
    import de_eval_first
    return importlib.reload(de_eval_first)


def test_bounds_rows_match_accuracy_run():
    rows = {r.step: r for r in _lab().results()}
    assert rows["det: policy number"].silent == 0 and rows["frontier: summary statements"].silent == 17
    assert all(r.n == 400 for r in rows.values())


def test_draft_lint_refuses_then_clean():
    lab = _lab(); steps = [(r.step, r.cls) for r in lab.results()]
    from fieldkit import evalfirst as E
    assert E.lint(steps, lab.contracts()) == ["frontier: summary statements: contract has no scorer"]
    assert E.lint(steps, lab.contracts(draft=False)) == []


def test_shared_set_is_largest_contract():
    lab = _lab(); assert max(c.n for c in lab.contracts()) == 781
