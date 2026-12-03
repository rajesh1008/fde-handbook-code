"""Lab-level checks for de_review_evidence.py (Definitive Edition, Chapter 8)."""
import de_review_evidence as L
from fieldkit import reviewstats as R

def test_uses_published_eighteen_of_twenty_three():
    r = L._review()
    assert r.accepted_points == 18 and r.committed == 23
    iv = R.accept_interval(18, 23)
    assert abs(iv.lo - 0.563) < 0.001 and abs(iv.hi - 0.925) < 0.001

def test_three_sprints_to_tell():
    t = R.sprints_to_tell(0.80, 0.60, 23)
    assert t.sprints == 3 and t.items == 60
