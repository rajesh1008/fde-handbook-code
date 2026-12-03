"""Retention and deletion schedules for the stores an AI system creates: prompt and response logs, traces,
gateway metadata, evaluation and gold sets, training snapshots, fine-tuned weights, embedding indexes,
decision and appeal records, backups and provider-side stores. A schedule row has a floor (the longest
minimum any cited rule or contract sets) and a ceiling (the shortest maximum), each with its source, an owner
and the stores it is derived from. The lint finds rows that cannot be satisfied, derived stores that outlive
their sources, and erasure paths that stop before the derived artifacts."""


def window(store):
    mins = [(d, src) for d, src in store.get("min", [])]
    maxs = [(d, src) for d, src in store.get("max", [])]
    floor = max(mins) if mins else (0, None)
    ceil = min(maxs) if maxs else (None, None)
    return floor, ceil


def lint(stores):
    by = {s["id"]: s for s in stores}
    f = []
    for s in stores:
        (fl, fsrc), (ce, csrc) = window(s)
        if not s.get("owner"):
            f.append(("RS1", s["id"], "no owner"))
        if s.get("set_days") is None:
            f.append(("RS2", s["id"], "no retention period set"))
        else:
            if s["set_days"] < fl:
                f.append(("RS3", s["id"], f"set {s['set_days']} d is below the floor {fl} d ({fsrc})"))
            if ce is not None and s["set_days"] > ce:
                f.append(("RS4", s["id"], f"set {s['set_days']} d is above the ceiling {ce} d ({csrc})"))
        if ce is not None and fl > ce:
            f.append(("RS5", s["id"], f"floor {fl} d ({fsrc}) exceeds ceiling {ce} d ({csrc}): escalate to counsel and the records owner"))
        for parent in s.get("derived_from", []):
            p = by.get(parent)
            if p and s.get("set_days") is not None and p.get("set_days") is not None and s["set_days"] > p["set_days"] \
                    and not s.get("outlive_reason"):
                f.append(("RS6", s["id"], f"derived store outlives its source {parent} ({s['set_days']} d > {p['set_days']} d) with no recorded reason"))
        if s.get("personal") and s.get("erasable") is False and not s.get("erasure_plan"):
            f.append(("RS7", s["id"], "holds personal data, cannot erase individual records, and has no erasure plan (retrain, expire or exclude)"))
        if s.get("hold") and s.get("auto_delete") and not s.get("hold_suspends_delete"):
            f.append(("RS8", s["id"], "legal hold does not suspend automatic deletion"))
    return f


def erase(stores, subject_stores):
    """Follow an erasure request from the stores that hold the subject directly through every derived store.
    Returns (reached, actions): actions say what each store must do."""
    children = {}
    for s in stores:
        for p in s.get("derived_from", []):
            children.setdefault(p, []).append(s["id"])
    by = {s["id"]: s for s in stores}
    seen, order, todo = set(), [], list(subject_stores)
    while todo:
        x = todo.pop(0)
        if x in seen:
            continue
        seen.add(x); order.append(x); todo += children.get(x, [])
    actions = []
    for x in order:
        s = by[x]
        if s.get("hold"):
            actions.append((x, "hold: record the request, suspend deletion, delete at hold release"))
        elif s.get("erasable", True):
            actions.append((x, "delete records for the subject"))
        elif s.get("erasure_plan"):
            actions.append((x, s["erasure_plan"]))
        else:
            actions.append((x, "NO PATH"))
    return order, actions
