"""System Usability Scale (Brooke, 1996): ten statements answered on a five-point agreement scale.

Scoring (as restated by Sauro, 2011): odd items contribute (response - 1), even items contribute (5 - response);
the sum (0 to 40) times 2.5 gives a score from 0 to 100. The score is not a percentage, and one study's mean is an
estimate with an interval, not a pass mark."""
from __future__ import annotations

ITEMS = (
    "I think that I would like to use this system frequently.",
    "I found the system unnecessarily complex.",
    "I thought the system was easy to use.",
    "I think that I would need the support of a technical person to be able to use this system.",
    "I found the various functions in this system were well integrated.",
    "I thought there was too much inconsistency in this system.",
    "I would imagine that most people would learn to use this system very quickly.",
    "I found the system very cumbersome to use.",
    "I felt very confident using the system.",
    "I needed to learn a lot of things before I could get going with this system.",
)


def score(responses: list[int] | tuple[int, ...]) -> float:
    """One participant's SUS score. Every one of the ten items must be answered with 1 to 5."""
    if len(responses) != 10:
        raise ValueError(f"SUS needs 10 answers, got {len(responses)}")
    total = 0
    for i, r in enumerate(responses, start=1):
        if r not in (1, 2, 3, 4, 5):
            raise ValueError(f"item {i}: answer {r!r} is not 1 to 5")
        total += (r - 1) if i % 2 == 1 else (5 - r)
    return total * 2.5


def naive_score(responses) -> float:
    """The common mistake: averaging raw answers as if every item were positive. Kept to show why it is wrong."""
    return (sum(responses) / len(responses) - 1) / 4 * 100
