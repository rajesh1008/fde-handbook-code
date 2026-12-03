"""fieldkit.weekscan (Definitive Edition, Chapter 8): what a scoping week can miss.

A five-day walk can inventory one path thoroughly and still leave a second path unasked and
unwalked. This module scores the week's artifacts against a path found later:

* `mentions(text, names)`: whether a string names a path (case-insensitive substring).
* `coverage(questions, names, through_day)`: how many questions answered by that day name the path.
* `volume_share(counts)`: each path's share of a counted volume.
* `lint_week(...)`: PATH-UNASKED when no answered question names a path; PATH-UNWALKED when a
  named path has no walked steps by that day.

The questions, path names, volumes and step counts are inputs. No new story events. Standard
library only.
"""
from __future__ import annotations
from dataclasses import dataclass


WEEKSCAN_VERSION = "1.0"


def mentions(text: str, names) -> bool:
    t = (text or "").lower()
    return any(n.lower() in t for n in names)


def _question_text(q) -> str:
    if isinstance(q, str):
        return q
    parts = [getattr(q, a, "") or "" for a in ("key", "text", "why", "expected", "edge", "answer")]
    return " ".join(str(p) for p in parts)


def _answered_through(questions, through_day: int | None):
    if through_day is None:
        return list(questions)
    out = []
    for q in questions:
        d = getattr(q, "day_answered", None)
        if d is not None and d <= through_day:
            out.append(q)
    return out


def coverage(questions, names, through_day: int | None = None) -> tuple[int, int]:
    rows = _answered_through(questions, through_day)
    hits = sum(1 for q in rows if mentions(_question_text(q), names))
    return hits, len(rows)


def volume_share(counts: dict[str, int]) -> dict[str, float]:
    total = sum(counts.values())
    if total <= 0:
        raise ValueError("volume counts must sum to more than zero")
    return {k: v / total for k, v in counts.items()}


@dataclass(frozen=True)
class WeekLint:
    through_day: int
    findings: list[str]

    def __bool__(self) -> bool:
        return not self.findings


def lint_week(questions, paths: dict[str, list[str]], walked: dict[str, int],
              through_day: int) -> WeekLint:
    answered = _answered_through(questions, through_day)
    findings: list[str] = []
    for name, names in paths.items():
        hits, n = coverage(answered, names)
        if hits == 0:
            findings.append(
                f"PATH-UNASKED {name}: 0 of {n} questions answered through day {through_day} name this path")
        if walked.get(name, 0) <= 0:
            findings.append(
                f"PATH-UNWALKED {name}: no steps walked through day {through_day}")
    return WeekLint(through_day, findings)
