"""Lab-level checks for de_week_miss.py (Definitive Edition, Chapter 8)."""
import question_bank as qb, pipeline as pl, de_week_miss as L
from fieldkit import weekscan as W

def test_day_18_has_no_fax_questions_or_steps():
    hits, n = W.coverage(qb.BANK, ["fax"], 18)
    assert hits == 0 and n == 29
    assert L._walked(18)["fax"] == 0 and L._walked(18)["electronic"] == 25
    lint = W.lint_week(qb.BANK, L.PATHS, L._walked(18), 18)
    assert any(f.startswith("PATH-UNASKED fax") for f in lint.findings)
    assert any(f.startswith("PATH-UNWALKED fax") for f in lint.findings)

def test_day_19_lint_is_clean_and_volume_is_published():
    lint = W.lint_week(qb.BANK, L.PATHS, L._walked(19), 19)
    assert lint.findings == []
    assert pl.VOLUME == {"electronic": 412, "fax": 253}
    sh = W.volume_share(pl.VOLUME)
    assert abs(sh["fax"] - 0.38) < 0.005
