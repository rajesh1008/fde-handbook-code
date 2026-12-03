"""The assurance crosswalk: one control, one piece of evidence, many frameworks. Each control row maps to
clauses that were read (sources.CLAUSES) in sources whose status is known (sources.SOURCES). The lint keeps
the crosswalk honest: no clause that was not read, no withdrawn or superseded source, no draft presented as a
requirement, no stale check, no control without evidence and an owner, and no applicability decided by anyone
but counsel. Profiles add the rows a sector requires (for example a public-sector overlay)."""
from .sources import SOURCES, CLAUSES, AS_OF, days_between

STALE_DAYS = 90


def lint(controls, as_of=AS_OF, sources=SOURCES, clauses=CLAUSES):
    f = []
    for c in controls:
        cid = c["id"]
        if not c.get("evidence"):
            f.append(("X1", cid, "no evidence artifact"))
        if not c.get("owner"):
            f.append(("X2", cid, "no owner"))
        for m in c["maps"]:
            sid, cl = m["src"], m["clause"]
            s = sources.get(sid)
            if s is None:
                f.append(("X3", cid, f"{sid}: source not in the register")); continue
            if s["status"] in ("withdrawn", "superseded"):
                f.append(("X4", cid, f"{sid} {cl}: source is {s['status']}"))
            if s["status"] == "draft" and m.get("as") == "requirement":
                f.append(("X5", cid, f"{sid}: a draft cited as a requirement"))
            if s["status"] == "not-read" and cl:
                f.append(("X6", cid, f"{sid} '{cl}': clause text was not read; map through the customer's own statement of applicability"))
            elif s["status"] != "not-read" and cl not in clauses.get(sid, set()):
                f.append(("X7", cid, f"{sid} '{cl}': clause not in the read set"))
            if days_between(s["checked"], as_of) > STALE_DAYS:
                f.append(("X8", cid, f"{sid}: last checked {s['checked']}, more than {STALE_DAYS} days before {as_of}"))
            if m.get("applies") not in (None, "counsel"):
                f.append(("X9", cid, f"{sid}: applicability recorded as '{m['applies']}' by someone other than counsel"))
    return f


def coverage(controls):
    fw = {}
    for c in controls:
        for m in c["maps"]:
            fw.setdefault(m["src"], set()).add(c["id"])
    evid = {}
    for c in controls:
        evid.setdefault(c["evidence"], set()).update(m["src"] for m in c["maps"])
    reuse = sum(len(v) for v in evid.values()) / max(1, len(evid))
    return {k: len(v) for k, v in sorted(fw.items())}, len(evid), reuse


def overlay(controls, profile):
    """Which required profile items no control maps to."""
    have = {(m["src"], m["clause"]) for c in controls for m in c["maps"]}
    return [item for item in profile["items"] if (item[0], item[1]) not in have]
