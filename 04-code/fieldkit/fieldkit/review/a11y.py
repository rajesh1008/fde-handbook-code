"""Accessible review surfaces: an automated WCAG 2.2 check of a review-screen specification.

Covers what can be computed from a component specification: text and non-text contrast (relative luminance
and contrast ratio as defined in WCAG 2.2), target size, keyboard operability, visible and unobscured focus,
color used alone, accessible names, adjustable time limits, redundant entry and status messages. What cannot
be computed (meaningful alternatives, a focus order that preserves meaning, a real screen-reader session, the
reviewer's own judgment of the workflow) is listed as manual checks. Passing the automated checks is not
conformance.
"""
from __future__ import annotations

PT_PX = 4.0 / 3.0       # CSS: 1pt = 4/3 px


def _lin(c8: int) -> float:
    c = c8 / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(hexcolor: str) -> tuple[int, int, int]:
    h = hexcolor.lstrip("#")
    assert len(h) == 6
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminance(hexcolor: str) -> float:
    r, g, b = (_lin(v) for v in rgb(hexcolor))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: str, bg: str) -> float:
    l1, l2 = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def large_text(px: float, bold: bool) -> bool:
    pt = px / PT_PX
    return pt >= 18 or (bold and pt >= 14)


MANUAL = [
    ("1.1.1", "A", "text alternatives say what each icon and chart means to a reviewer"),
    ("1.3.1", "A", "headings, tables and form groups are exposed as structure, not only drawn"),
    ("2.4.3", "A", "focus order follows the review task: case, evidence, AI draft, decision, reason"),
    ("2.4.11", "AA", "no sticky header, footer or panel hides the focused control at real zoom levels"),
    ("1.4.10", "AA", "the screen reflows at 320 CSS pixels wide without two-dimensional scrolling"),
    ("AT", "-", "a reviewer who uses a screen reader completes ten disputes end to end, timed"),
    ("TASK", "-", "reviewers with and without assistive technology rate the workload (NASA-TLX)"),
]


def check(surface: dict) -> list[tuple[str, str, str, str]]:
    """Return (criterion, level, component, finding) for every automated failure."""
    out = []
    page = surface.get("page", "#FFFFFF")
    for c in surface["components"]:
        cid = c["id"]
        if "fg" in c and "bg" in c and c.get("text", True):
            need = 3.0 if large_text(c.get("px", 16), c.get("bold", False)) else 4.5
            r = contrast(c["fg"], c["bg"])
            if r < need:
                out.append(("1.4.3", "AA", cid, f"text contrast {r:.2f}:1 below {need:.1f}:1"))
        if "edge" in c:
            r = contrast(c["edge"], c["bg"])
            if r < 3.0:
                out.append(("1.4.11", "AA", cid, f"non-text contrast {r:.2f}:1 below 3:1"))
        if c.get("interactive"):
            w, h = c.get("target", (44, 44))
            if (w < 24 or h < 24) and not c.get("spaced", False):
                out.append(("2.5.8", "AA", cid, f"target {w}x{h} CSS px, under 24x24 and not spaced"))
            if not c.get("keyboard", True):
                out.append(("2.1.1", "A", cid, "not operable from the keyboard"))
            if not c.get("focus_visible", True):
                out.append(("2.4.7", "AA", cid, "no visible focus indicator"))
            elif "focus" in c and contrast(c["focus"], page) < 3.0:
                out.append(("1.4.11", "AA", cid, f"focus indicator contrast {contrast(c['focus'], page):.2f}:1 below 3:1 against the page"))
            if not c.get("name"):
                out.append(("4.1.2", "A", cid, "no accessible name"))
            if c.get("obscured_by_sticky"):
                out.append(("2.4.11", "AA", cid, "entirely hidden by author content when focused"))
        if c.get("color_only"):
            out.append(("1.4.1", "A", cid, "meaning carried by color alone"))
        if c.get("reenter"):
            out.append(("3.3.7", "A", cid, "asks again for information entered earlier in the same process"))
        if c.get("status") and not c.get("live_region"):
            out.append(("4.1.3", "AA", cid, "status message not exposed to assistive technology"))
    t = surface.get("timeout")
    if t:
        ok = t.get("can_turn_off") or t.get("adjust_factor", 1) >= 10 or (
            t.get("warn_s", 0) >= 20 and t.get("extend_simple") and t.get("extend_times", 0) >= 10)
        if not ok:
            out.append(("2.2.1", "A", "session", f"{t['minutes']}-minute time limit cannot be turned off, adjusted or extended"))
    return out


WHITE = "#FFFFFF"


def draft_surface() -> dict:
    return {"name": "Kestrel review screen v1", "timeout": {"minutes": 5, "warn_s": 0},
            "components": [
                dict(id="case-text", fg="#9AA0A6", bg=WHITE, px=14),
                dict(id="ai-badge", fg=WHITE, bg="#34A853", px=12, bold=True),
                dict(id="confidence-dot", text=False, color_only=True, edge="#F4B400", bg=WHITE),
                dict(id="approve", interactive=True, target=(20, 20), spaced=False, name="Approve",
                     fg=WHITE, bg="#1A73E8", px=14, focus_visible=False),
                dict(id="override", interactive=True, target=(20, 20), spaced=False, name=None,
                     fg=WHITE, bg="#D93025", px=14, focus_visible=False),
                dict(id="reason-menu", interactive=True, target=(160, 28), name="Override reason", keyboard=False,
                     fg="#202124", bg=WHITE, px=14, focus="#C6DAFC"),
                dict(id="case-id-confirm", interactive=True, target=(160, 28), name="Case number", reenter=True,
                     fg="#202124", bg=WHITE, px=14, focus="#1A73E8", obscured_by_sticky=True),
                dict(id="saved-toast", fg="#202124", bg="#E8F0FE", px=14, status=True, live_region=False),
            ]}


def revised_surface() -> dict:
    return {"name": "Kestrel review screen v2",
            "timeout": {"minutes": 5, "warn_s": 60, "extend_simple": True, "extend_times": 20},
            "components": [
                dict(id="case-text", fg="#3C4043", bg=WHITE, px=16),
                dict(id="ai-badge", fg=WHITE, bg="#137333", px=14, bold=True),
                dict(id="confidence-label", fg="#202124", bg=WHITE, px=14, edge="#5F6368"),
                dict(id="approve", interactive=True, target=(96, 32), name="Approve draft", fg=WHITE, bg="#1A73E8",
                     px=16, focus="#174EA6"),
                dict(id="override", interactive=True, target=(96, 32), name="Override draft", fg=WHITE, bg="#B3261E",
                     px=16, focus="#174EA6"),
                dict(id="reason-menu", interactive=True, target=(200, 32), name="Override reason", fg="#202124",
                     bg=WHITE, px=16, focus="#174EA6"),
                dict(id="saved-status", fg="#202124", bg="#E8F0FE", px=14, status=True, live_region=True),
            ]}
