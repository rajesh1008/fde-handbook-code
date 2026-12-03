"""Definitive Edition, Chapter 8 (Section 'What five days can miss'): coverage of Greystone's
days-15-to-18 artifacts against the fax path found on day 19.

The question bank, the electronic and fax step lists, and the two-clinic volume (412 electronic,
253 fax) are the chapter's existing lab data in question_bank.py and pipeline.py. This script does
not add story events or republish the option A/B/C cost table.
Run: python de_week_miss.py coverage | lint | volume
"""
import sys
import _path  # noqa: F401
import question_bank as qb
import pipeline as pl
from fieldkit import weekscan as W

PATHS = {"electronic": ["electronic", "ehr"], "fax": ["fax"]}


def _walked(through_day: int) -> dict:
    # electronic path walked Wednesday (day 17); fax path walked Friday (day 19) after 09:40
    return {
        "electronic": len(pl.ELECTRONIC) if through_day >= 17 else 0,
        "fax": len(pl.FAX) if through_day >= 19 else 0,
    }


def coverage():
    print(f"{'day':>5}  {'answered':>9}  {'name fax':>8}  {'name electronic':>16}  walked fax  walked electronic")
    for d in (15, 16, 17, 18, 19):
        fx, n = W.coverage(qb.BANK, PATHS["fax"], d)
        el, _ = W.coverage(qb.BANK, PATHS["electronic"], d)
        w = _walked(d)
        print(f"{d:>5}  {n:>9}  {fx:>8}  {el:>16}  {w['fax']:>10}  {w['electronic']:>18}")
    open_q = [q.key for q in qb.BANK if q.day_answered is None]
    print(f"unanswered after day 19: {', '.join(open_q) if open_q else 'none'} "
          f"(neither is a channel question)")
    print("fax is named only on day 19, in M11, M14 and S15; those three answers are the published bank")


def lint():
    for d in (18, 19):
        report = W.lint_week(qb.BANK, PATHS, _walked(d), d)
        print(f"lint through day {d}: " + ("clean" if report else f"{len(report.findings)} finding(s)"))
        for f in report.findings:
            print("  " + f)


def volume():
    sh = W.volume_share(pl.VOLUME)
    total = sum(pl.VOLUME.values())
    steps = {"electronic": len(pl.ELECTRONIC), "fax": len(pl.FAX)}
    step_sh = W.volume_share(steps)
    print(f"{'path':<12}{'referrals':>10}{'share':>8}  {'steps':>6}{'share':>8}")
    for k in ("electronic", "fax"):
        print(f"{k:<12}{pl.VOLUME[k]:>10}{sh[k]:>8.1%}  {steps[k]:>6}{step_sh[k]:>8.1%}")
    print(f"{'both':<12}{total:>10}{1:>8.1%}  {sum(steps.values()):>6}{1:>8.1%}")
    print("volume and step counts are the published two-clinic inventory; "
          "they were not visible in the days-15-to-18 walk")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "coverage"
    {"coverage": coverage, "lint": lint, "volume": volume}[mode]()
