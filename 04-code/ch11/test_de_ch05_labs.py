"""Tests for the Definitive Edition Chapter 5 labs (stand-in data)."""
import _path  # noqa: F401
from fieldkit.adoption import lint, ladder, share_of_work
import greystone_change as g


def test_v0_not_ready_v1_clean():
    assert sum(1 for f in lint(g.V0) if f[0] == "BLOCK") == 17
    assert lint(g.V1) == []


def test_reviewers_net_load_rises_and_sponsor_told():
    r = [x for x in g.V1.roles if "reviewers" in x.role][0]
    assert r.net_hours > 0 and r.sponsor_told_of_load


def test_logins_full_work_not():
    L = {k: s for k, c, d, s in ladder(g.rollout(8))}
    assert L["logged in"] == 1.0 and 0.55 < L["work through the system"] < 0.65


def test_clustered_interval_much_wider():
    r = share_of_work(g.rollout(8), draws=4000)
    assert (r["cluster"][1] - r["cluster"][0]) > 5 * (r["wilson"][1] - r["wilson"][0])
