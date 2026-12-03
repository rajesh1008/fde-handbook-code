"""Model cards (Mitchell et al., arXiv:1810.03993), datasheets for datasets (Gebru et al., arXiv:1803.09010)
and a system card, generated from the register and linted. The section names are the papers' own; the lint
adds the checks a reviewer applies: every quantitative claim names its data, its scorer, n and an interval,
every group result carries n, and every limit has a control and an owner."""
MODEL_CARD = ("Model Details", "Intended Use", "Factors", "Metrics", "Evaluation Data", "Training Data",
              "Quantitative Analyses", "Ethical Considerations", "Caveats and Recommendations")
DATASHEET = ("Motivation", "Composition", "Collection Process", "Preprocessing/cleaning/labeling", "Uses",
             "Distribution", "Maintenance")
SYSTEM_CARD = ("Decides", "Never decides", "Components", "Human oversight", "Limits and controls",
               "Monitoring", "Contest path", "Owners and contacts")
REQUIRED = {"model": MODEL_CARD, "dataset": DATASHEET, "system": SYSTEM_CARD}


def lint(card):
    f = []
    req = REQUIRED[card["type"]]
    for s in req:
        if not card["sections"].get(s):
            f.append(("CD1", card["id"], f"missing section: {s}"))
    for q in card.get("claims", []):
        miss = [k for k in ("data", "scorer", "n", "interval") if not q.get(k)]
        if miss:
            f.append(("CD2", card["id"], f"claim '{q['text']}' lacks {', '.join(miss)}"))
    for g in card.get("groups", []):
        if not g.get("n"):
            f.append(("CD3", card["id"], f"group result '{g['group']}' has no n"))
    for lim in card.get("limits", []):
        if not lim.get("control") or not lim.get("owner"):
            f.append(("CD4", card["id"], f"limit '{lim['text']}' has no control or owner"))
    if not card.get("pin"):
        f.append(("CD5", card["id"], "no version pin: the card cannot be matched to what runs"))
    if card.get("generated") is not True:
        f.append(("CD6", card["id"], "hand-written card: regenerate from the register so it cannot drift"))
    return f
