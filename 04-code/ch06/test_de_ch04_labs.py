"""Definitive Edition Chapter 4 lab checks (stand-in Caldwell data)."""
import os, sys
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fieldkit"))
import caldwell_discovery as cd
from fieldkit.discovery_stats import saturation, chao2, stratified_total


def test_document_level_coverage_is_fooled_on_day_12():
    docs = cd.watched_documents(upto=12)
    s = saturation(Counter(d.path for d in docs))
    unseen = sum(p.volume for p in cd.PATHS if p.pid not in {d.path for d in docs})
    assert s.coverage == 1.0 and unseen / sum(p.volume for p in cd.PATHS) > 0.3


def test_session_level_estimate_exceeds_observed_on_day_14():
    inc = [set(c) for d, w, wh, c in cd.SESSIONS if d <= 14]
    assert chao2(inc) > len(set().union(*inc))


def test_p11_never_shadowed():
    assert "P11" not in {d.path for d in cd.watched_documents()}


def test_hours_estimate_close_to_volumes_listing():
    from collections import defaultdict
    s = defaultdict(list)
    for d in cd.watched_documents():
        s[d.path].append(d.work_min)
    h, se, _ = stratified_total({p.pid: p.volume for p in cd.PATHS}, s)
    assert 2300 < h < 2400 and se / h < 0.06
