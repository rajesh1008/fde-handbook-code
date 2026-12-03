"""Accessibility of the delivered end-user surface: a card shown inside the productivity suite.

The automated checks reuse fieldkit.review.a11y (WCAG 2.2 contrast, target size, keyboard, focus, names,
color alone, timing, status messages). What is new here is ownership: the host platform renders the frame,
the chrome and some controls, and the team owns the content and the card schema. A finding is assigned to
the party that can fix it, so the host's part becomes a question for the host, not a defect the team hides."""
from __future__ import annotations
from fieldkit.review import a11y

MANUAL = [
    ("1.1.1", "A", "ours", "each photo, chart or icon in the card has a text alternative that says what it means for the claim"),
    ("1.4.10", "AA", "shared", "the card reflows in the suite's narrow side panel (320 CSS px) without two-way scrolling"),
    ("1.2.1", "A", "ours", "any recorded call the card plays has a text alternative with equivalent information, such as a transcript"),
    ("AT", "-", "shared", "an adjuster who uses a screen reader completes T1 to T5 in the host, timed, with the host's own reader support"),
    ("4.1.3", "AA", "shared", "the partial-answer banner is announced when it appears, in the host's real rendering, not only in our markup"),
]


def check(card: dict) -> list[tuple[str, str, str, str, str]]:
    """(criterion, level, component, owner, finding) for every automated failure."""
    owners = {c["id"]: c.get("owner", "ours") for c in card["components"]}
    owners["session"] = card.get("timeout_owner", "host")
    return [(sc, lvl, cid, owners.get(cid, "ours"), f) for sc, lvl, cid, f in a11y.check(card)]


W = "#FFFFFF"


def draft_card() -> dict:
    return {"name": "claims card v1 (in-suite)", "timeout": {"minutes": 10, "warn_s": 0}, "timeout_owner": "ours",
            "components": [
                dict(id="fact-text", fg="#8A8F98", bg=W, px=13, owner="ours"),
                dict(id="partial-banner", fg="#5A4310", bg="#FFF5E0", px=13, status=True, live_region=False,
                     color_only=True, owner="ours"),
                dict(id="source-chip", interactive=True, target=(18, 18), spaced=False, name="Source",
                     fg="#1F3A5F", bg="#E8EDF3", px=11, owner="ours", focus="#9DB4D6"),
                dict(id="draft-change", interactive=True, target=(88, 32), name="Draft change", fg=W, bg="#1A73E8",
                     px=14, owner="ours", focus="#174EA6"),
                dict(id="wrong-fact", interactive=True, target=(20, 20), spaced=False, name=None, fg="#5F6368",
                     bg=W, px=12, owner="ours", focus_visible=False),
                dict(id="open-console", interactive=True, target=(120, 32), name="Open in claims system",
                     fg="#1F3A5F", bg=W, px=14, keyboard=False, owner="ours", focus="#174EA6"),
                dict(id="host-close", interactive=True, target=(16, 16), spaced=False, name="Close", fg="#3C4043",
                     bg=W, px=12, owner="host", focus="#174EA6"),
            ]}


def revised_card() -> dict:
    c = draft_card()
    c["name"] = "claims card v2 (in-suite)"
    c["timeout"] = {"minutes": 10, "warn_s": 60, "extend_simple": True, "extend_times": 20}
    comp = {x["id"]: x for x in c["components"]}
    comp["fact-text"].update(fg="#3C4043", px=14)
    comp["partial-banner"].update(live_region=True, color_only=False)
    comp["source-chip"].update(target=(32, 24), px=13, focus="#174EA6", name="Source: policy record")
    comp["wrong-fact"].update(target=(32, 24), name="Report a wrong fact", focus_visible=True, focus="#174EA6", fg="#3C4043")
    comp["open-console"].update(keyboard=True)
    # host-close is rendered by the host: the team reports it to the host and does not hide it
    return c
