"""The processing-purpose register and its DPIA screen. One row per purpose, not per system: a prompt log
kept for debugging and the same log reused to evaluate a new model are two purposes. The lint never decides a
lawful basis or whether a DPIA is legally required; it checks that someone accountable decided and wrote it down,
and it flags the screening conditions named in GDPR Art 35(3) so the privacy owner sees them."""

ART35_3 = {"a": "systematic and extensive evaluation of personal aspects, based on automated processing, with decisions that have legal or similarly significant effects",
           "b": "large-scale processing of special categories (Art 9(1)) or criminal-offence data",
           "c": "systematic monitoring of a publicly accessible area on a large scale"}


def screen(p):
    hits = []
    if p.get("automated_decision") and p.get("significant_effect"):
        hits.append("a")
    if p.get("special_category") and p.get("large_scale"):
        hits.append("b")
    if p.get("public_monitoring"):
        hits.append("c")
    return hits


def lint(rows):
    f = []
    for p in rows:
        pid = p["id"]
        if not p.get("basis"):
            f.append(("DP1", pid, "no lawful basis recorded by the privacy owner"))
        if p.get("special_category") and not p.get("art9_condition"):
            f.append(("DP2", pid, "special-category data with no Art 9 condition recorded"))
        hits = screen(p)
        if hits and p.get("dpia") not in ("done", "in progress"):
            f.append(("DP3", pid, "Art 35(3) screen hit (" + ",".join(hits) + ") with no DPIA recorded"))
        if not hits and not p.get("screen_recorded"):
            f.append(("DP4", pid, "no DPIA screening decision recorded"))
        if p.get("reuse_of") and not p.get("compatibility"):
            f.append(("DP5", pid, f"reuses data collected for {p['reuse_of']} with no compatibility assessment"))
        if not p.get("owner"):
            f.append(("DP6", pid, "no accountable owner"))
        if not p.get("retention_ref"):
            f.append(("DP7", pid, "no retention schedule row"))
    return f
