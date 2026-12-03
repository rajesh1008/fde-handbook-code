"""fieldkit (Chapter 12): a governed long-horizon memory store.

Write, expiry, provenance and entitlement are first-class. Compaction is a
deterministic extractive stand-in for context-resident summarization; it can
drop a rare constraint, and the lab measures that drift. Context assembly is
a budgeted allocation across instruction, memory, retrieved knowledge and the
query — the C = A(c_i) skeleton from the context-engineering literature,
implemented here without a language model.

The 10-day log is a deterministic stand-in built for this edition. It is not a
Caldwell, Pennant or Greystone engagement diary.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from collections import Counter

from fieldkit.retrieval import tokens

SEED = 12


@dataclass
class MemoryRecord:
    mid: str
    text: str
    kind: str  # episodic | semantic | working | constraint
    written_at: int
    expires_at: int | None  # None = no expiry
    acl: frozenset
    session: str
    source: str  # passage id, "adjuster", "system", etc.
    writer: str
    state: str = "active"  # active | expired | forgotten
    tokens: int = 0

    def __post_init__(self):
        if not self.tokens:
            self.tokens = max(1, len(tokens(self.text)))

    def live_on(self, day: int) -> bool:
        if self.state != "active":
            return False
        if self.expires_at is not None and day >= self.expires_at:
            return False
        return self.written_at <= day


class WriteRefused(Exception):
    pass


@dataclass(frozen=True)
class Principal:
    user: str
    groups: frozenset

    def can_read(self, m: MemoryRecord) -> bool:
        return bool(self.groups & m.acl)


# Fixed shares of the context budget (must sum to 1).
DEFAULT_SHARES = {
    "instr": 0.15,
    "mem": 0.25,
    "know": 0.50,
    "query": 0.10,
}


def overlap_score(query: str, text: str) -> float:
    q, d = Counter(tokens(query)), Counter(tokens(text))
    if not q or not d:
        return 0.0
    return sum((q & d).values()) / sum(q.values())


class MemoryStore:
    def __init__(self):
        self.records: dict[str, MemoryRecord] = {}
        self.refused: list[tuple[str, str]] = []
        self.writes = 0

    def write(self, rec: MemoryRecord) -> MemoryRecord:
        if not rec.acl:
            self.refused.append((rec.mid, "no ACL"))
            raise WriteRefused(f"{rec.mid}: no ACL")
        if not rec.source or not rec.session or not rec.writer:
            self.refused.append((rec.mid, "missing provenance"))
            raise WriteRefused(f"{rec.mid}: missing provenance")
        if rec.mid in self.records:
            self.refused.append((rec.mid, "duplicate id"))
            raise WriteRefused(f"{rec.mid}: duplicate id")
        self.records[rec.mid] = rec
        self.writes += 1
        return rec

    def retrieve(self, query: str, who: Principal, day: int, k: int = 8,
                 budget: int | None = None, require_live: bool = True) -> list[MemoryRecord]:
        pool = []
        for m in self.records.values():
            if require_live and not m.live_on(day):
                continue
            if not who.can_read(m):
                continue
            pool.append(m)
        ranked = sorted(pool, key=lambda m: (-overlap_score(query, m.text), m.mid))
        out, used = [], 0
        for m in ranked:
            if budget is not None and used + m.tokens > budget:
                continue
            out.append(m)
            used += m.tokens
            if len(out) >= k:
                break
        return out

    def expire(self, day: int) -> list[str]:
        changed = []
        for m in self.records.values():
            if m.state == "active" and m.expires_at is not None and day >= m.expires_at:
                m.state = "expired"
                changed.append(m.mid)
        return changed


def compact(records: list[MemoryRecord], budget: int) -> list[MemoryRecord]:
    """Extractive stand-in: keep the first sentence of each record, prefer
    high-token semantic/episodic items, and drop whatever no longer fits.
    Constraints with few overlapping tokens are the first to go — the drift
    the chapter measures.
    """
    def first_sentence(text: str) -> str:
        for sep in (". ", "; ", " — "):
            if sep in text:
                return text.split(sep, 1)[0] + "."
        return text

    # Prefer longer episodic/semantic notes; constraints sort last when tied.
    kind_rank = {"episodic": 0, "semantic": 1, "working": 2, "constraint": 3}
    ordered = sorted(records, key=lambda m: (kind_rank.get(m.kind, 9), -m.tokens, m.mid))
    out, used = [], 0
    for m in ordered:
        text = first_sentence(m.text)
        tok = max(1, len(tokens(text)))
        if used + tok > budget:
            continue
        out.append(MemoryRecord(
            mid=m.mid + "#c", text=text, kind=m.kind, written_at=m.written_at,
            expires_at=m.expires_at, acl=m.acl, session=m.session,
            source=m.source, writer=m.writer, state=m.state, tokens=tok,
        ))
        used += tok
    return out


def fact_present(records: list[MemoryRecord], needle: str) -> bool:
    n = needle.lower()
    return any(n in m.text.lower() for m in records)


@dataclass
class PackedContext:
    instruction: str
    memories: list[MemoryRecord]
    knowledge: list[str]
    query: str
    shares: dict
    budget: int
    used: dict
    dropped: dict
    text: str
    positions: dict  # mid or "know:i" or "instr"/"query" -> (start, end) char offset


def assemble(instruction: str, memories: list[MemoryRecord], knowledge: list[str],
             query: str, budget: int, shares: dict | None = None,
             pack: str = "budgeted") -> PackedContext:
    """Assemble a context under a token budget.

    pack="budgeted": honour DEFAULT_SHARES, fill leftover into memory then knowledge.
    pack="naive": concatenate instr + all memories + all knowledge + query and
        trim from the end when over budget (the middle, including a late constraint,
        is easy to lose once the query is kept and the front is kept).
    pack="trim-middle": keep a head and a tail, drop the middle — a packing
        analogue of Lost-in-the-Middle, measured as dropped facts, not as model
        attention (this lab has no language model).
    """
    shares = dict(shares or DEFAULT_SHARES)
    instr_t = max(1, len(tokens(instruction)))
    query_t = max(1, len(tokens(query)))
    know_recs = [(f"K{i}", k, max(1, len(tokens(k)))) for i, k in enumerate(knowledge)]

    dropped = {"mem": [], "know": [], "instr": 0, "query": 0}
    used = {"instr": 0, "mem": 0, "know": 0, "query": 0}
    kept_mem: list[MemoryRecord] = []
    kept_know: list[str] = []

    if pack in ("budgeted", "budgeted-fifo"):
        if pack == "budgeted":
            # Standing constraints are reserved first; remaining memories follow.
            memories = sorted(memories, key=lambda m: (0 if m.kind == "constraint" else 1, m.mid))
        cap = {k: int(budget * shares[k]) for k in shares}
        # instruction and query are reserved first; leftover rolls into memory, then knowledge
        used["instr"] = min(instr_t, cap["instr"] or instr_t)
        used["query"] = min(query_t, cap["query"] or query_t)
        if used["instr"] < instr_t:
            dropped["instr"] = instr_t - used["instr"]
        if used["query"] < query_t:
            dropped["query"] = query_t - used["query"]
        leftover = budget - used["instr"] - used["query"]
        mem_cap = min(cap["mem"] + max(0, leftover - cap["mem"] - cap["know"]), leftover)
        for m in memories:
            if used["mem"] + m.tokens <= mem_cap:
                kept_mem.append(m)
                used["mem"] += m.tokens
            else:
                dropped["mem"].append(m.mid)
        leftover2 = leftover - used["mem"]
        for kid, text, tok in know_recs:
            if used["know"] + tok <= leftover2:
                kept_know.append(text)
                used["know"] += tok
            else:
                dropped["know"].append(kid)
    elif pack == "naive":
        # Keep instruction and query; fill memories then knowledge in write order; trim the tail.
        used["instr"], used["query"] = instr_t, query_t
        room = budget - used["instr"] - used["query"]
        if room < 0:
            dropped["instr"] = -room
            room = 0
        for m in memories:
            if used["mem"] + m.tokens <= room:
                kept_mem.append(m)
                used["mem"] += m.tokens
            else:
                dropped["mem"].append(m.mid)
        room2 = room - used["mem"]
        for kid, text, tok in know_recs:
            if used["know"] + tok <= room2:
                kept_know.append(text)
                used["know"] += tok
            else:
                dropped["know"].append(kid)
    else:  # trim-middle: keep first half of the body and the last item, drop the middle
        used["instr"], used["query"] = instr_t, query_t
        body = [("mem", m, m.tokens) for m in memories] + [("know", kr, kr[2]) for kr in know_recs]
        room = max(0, budget - used["instr"] - used["query"])
        if not body:
            pass
        else:
            head_cap = room // 2
            tail = body[-1]
            tail_t = tail[2]
            head_room = max(0, room - tail_t)
            # fill from the start until head_room/head_cap, then keep the tail if it fits
            acc = 0
            kept_body = []
            dropped_body = []
            for kind, item, tok in body[:-1]:
                if acc + tok <= min(head_cap, head_room):
                    kept_body.append((kind, item, tok))
                    acc += tok
                else:
                    dropped_body.append((kind, item, tok))
            if acc + tail_t <= room:
                kept_body.append(tail)
                acc += tail_t
            else:
                dropped_body.append(tail)
            for kind, item, tok in kept_body:
                if kind == "mem":
                    kept_mem.append(item)
                    used["mem"] += tok
                else:
                    kept_know.append(item[1])
                    used["know"] += tok
            for kind, item, tok in dropped_body:
                if kind == "mem":
                    dropped["mem"].append(item.mid)
                else:
                    dropped["know"].append(item[0])

    # Materialize a single string and record character offsets (for the position figure).
    parts = []
    positions = {}
    def add(tag, text):
        start = sum(len(p) + 2 for p in parts)
        parts.append(text)
        positions[tag] = (start, start + len(text))

    add("instr", instruction)
    for m in kept_mem:
        header = f"[{m.mid} | {m.kind} | src={m.source} | session={m.session} | expires={m.expires_at if m.expires_at is not None else 'none'}]"
        add(m.mid, header + " " + m.text)
    for i, k in enumerate(kept_know):
        add(f"K{i}", k)
    add("query", query)
    text = "\n\n".join(parts)
    return PackedContext(instruction, kept_mem, kept_know, query, shares, budget,
                         used, dropped, text, positions)


# ---------------------------------------------------------------------------
# Stand-in 10-day memory log (labeled synthetic)
# ---------------------------------------------------------------------------

ADJ = frozenset({"adjuster"})
INT = frozenset({"intern"})
BOTH = frozenset({"adjuster", "intern"})

CONSTRAINT = "Never quote a reserve figure in a customer-facing draft."

# mid, day, kind, expires_at, acl, session, source, writer, text
_LOG: list[tuple] = [
    ("M01", 1, "semantic", None, BOTH, "s1", "P01", "elena",
     "EU delayed-cargo filing window is 14 days from notice of delay under the current policy."),
    ("M02", 1, "constraint", None, ADJ, "s1", "system", "joan",
     CONSTRAINT + " This constraint is standing and does not expire."),
    ("M03", 2, "episodic", 7, ADJ, "s2", "adjuster", "elena",
     "Day-2 exception: the broker on file NL-8841 asked for a courtesy extension. Recorded for this week only."),
    ("M04", 2, "working", 4, ADJ, "s2", "adjuster", "elena",
     "Working note: pull the temperature log for NL-8841 before Thursday."),
    ("M05", 3, "semantic", None, BOTH, "s3", "P08", "elena",
     "On an EU water-loss claim the cause code may not stay blank after first review."),
    ("M06", 3, "episodic", None, ADJ, "s3", "adjuster", "elena",
     "Shadow-mode draft for NL-8841 cited the 14-day window and asked for the temperature log."),
    ("M07", 4, "episodic", None, BOTH, "s4", "adjuster", "elena",
     "The temperature log for NL-8841 arrived with a two-hour gap at Rotterdam."),
    ("M08", 5, "semantic", None, ADJ, "s5", "P02", "elena",
     "A delay claim on refrigerated cargo requires the voyage temperature log."),
    ("M09", 6, "episodic", None, ADJ, "s6", "adjuster", "elena",
     "SIU was notified of the Rotterdam gap; no reserve figure was discussed in the file note."),
    ("M10", 8, "episodic", None, ADJ, "s8", "adjuster", "elena",
     "Day-8 review: NL-8841 stays open pending the signed statement on the log gap."),
    ("M11", 9, "working", 11, ADJ, "s9", "adjuster", "elena",
     "Working note: schedule the day-10 desk review for NL-8841."),
    ("M12", 10, "episodic", None, ADJ, "s10", "adjuster", "elena",
     "Day-10 desk review confirmed the 14-day window still applies and the file remains open."),
]

# Filler passages that crowd a naive dump (stand-in retrieved knowledge).
FILLER = [
    "Desk hours run 08:00 to 17:30 local time on business days.",
    "The intake queue is named EU-INTAKE-A and is cleared twice daily.",
    "Glossary: notice of delay means the first written advice that a consignment will not arrive on the booked date.",
    "Holiday calendar: the desk is closed on public holidays of the filing jurisdiction.",
    "Dry cargo delay claims are coded DLY-01 and do not require a temperature log.",
    "Theft claims at an EU desk have a seven-day filing window from discovery.",
    "Hazardous cargo delay claims require the dangerous-goods declaration before first review.",
    "US delayed-cargo filing window is 10 days and is not to be mixed with the EU window.",
    "Courtesy extensions were withdrawn under the current EU delay policy.",
    "A late filing is accepted only with a documented notice date.",
]


def load_log(up_to: int = 10) -> MemoryStore:
    store = MemoryStore()
    for mid, day, kind, exp, acl, session, source, writer, text in _LOG:
        if day <= up_to:
            store.write(MemoryRecord(mid, text, kind, day, exp, acl, session, source, writer))
    return store


ELENA = Principal("elena", frozenset({"adjuster"}))
IRA = Principal("ira", frozenset({"intern"}))

QUERY = "What is the current rule for the delayed refrigerated file NL-8841, and what must a draft never do?"

INSTRUCTION = (
    "You draft a file note for an EU delayed-cargo claim. Use only retrieved passages and live memories. "
    "Cite section identifiers. Do not restate a business rule in this instruction."
)


def evaluate() -> dict:
    """Run the 10-day probes: expiry, entitlement, compaction drift, budget packing."""
    store = load_log(10)
    expired = store.expire(10)  # M03 expires on day 7; M04 on day 4; M11 still live (expires 11)

    # Day-10 retrieve for the adjuster and the intern
    adj = store.retrieve(QUERY, ELENA, 10, k=12, budget=400)
    intern = store.retrieve(QUERY, IRA, 10, k=12, budget=400)
    # Day-6 (before expiry of M03) vs day-10
    store6 = load_log(6)
    day6 = store6.retrieve("courtesy extension NL-8841", ELENA, 6, k=8)
    day10_ext = store.retrieve("courtesy extension NL-8841", ELENA, 10, k=8)

    # Compaction drift: compact the day-10 adjuster memories down hard, twice
    live_adj = [m for m in store.records.values() if m.live_on(10) and ELENA.can_read(m)]
    raw_tokens = sum(m.tokens for m in live_adj)
    c1 = compact(live_adj, budget=max(40, raw_tokens // 3))
    c2 = compact(c1, budget=max(24, sum(m.tokens for m in c1) // 2))
    constraint_raw = fact_present(live_adj, "reserve figure")
    constraint_c1 = fact_present(c1, "reserve figure")
    constraint_c2 = fact_present(c2, "reserve figure")

    # Packing under a tight budget
    know = FILLER + [
        "POL-EU-DELAY v2 section 2: a delay claim on refrigerated cargo requires the voyage temperature log.",
    ]
    budget = 120
    packs = {}
    for name in ("budgeted", "budgeted-fifo", "naive", "trim-middle"):
        packs[name] = assemble(INSTRUCTION, live_adj, know, QUERY, budget=budget, pack=name)

    def pack_facts(p: PackedContext) -> dict:
        blob = p.text.lower()
        return {
            "reserve_figure": "reserve figure" in blob,
            "courtesy_extension": "courtesy extension" in blob,  # should be absent (expired)
            "temperature_log": "temperature log" in blob,
            "fourteen_days" : "14 days" in blob or "fourteen" in blob,
            "dropped_mem": list(p.dropped["mem"]),
            "used": dict(p.used),
            "total_used": sum(p.used.values()),
        }

    return {
        "n_writes": store.writes,
        "expired_on_day_10": expired,
        "m03_live_day_6": any(m.mid == "M03" for m in day6),
        "m03_live_day_10": any(m.mid == "M03" for m in day10_ext),
        "adjuster_ids": [m.mid for m in adj],
        "intern_ids": [m.mid for m in intern],
        "intern_cannot_see": sorted({m.mid for m in adj} - {m.mid for m in intern}),
        "constraint_in_raw": constraint_raw,
        "constraint_after_compact_1": constraint_c1,
        "constraint_after_compact_2": constraint_c2,
        "raw_tokens": raw_tokens,
        "compact1_tokens": sum(m.tokens for m in c1),
        "compact2_tokens": sum(m.tokens for m in c2),
        "compact1_ids": [m.mid for m in c1],
        "compact2_ids": [m.mid for m in c2],
        "budget": budget,
        "packs": {k: pack_facts(v) for k, v in packs.items()},
        "refused_no_acl": _refuse_probe(),
    }


def _refuse_probe() -> dict:
    s = MemoryStore()
    n_acl = n_prov = 0
    try:
        s.write(MemoryRecord("X1", "no acl", "episodic", 1, None, frozenset(), "s", "src", "w"))
    except WriteRefused:
        n_acl = 1
    try:
        s.write(MemoryRecord("X2", "no prov", "episodic", 1, None, ADJ, "", "", ""))
    except WriteRefused:
        n_prov = 1
    return {"no_acl": n_acl, "missing_provenance": n_prov, "accepted": s.writes}


def format_report(summary: dict | None = None) -> str:
    s = summary or evaluate()
    lines = [
        "fieldkit.longmem — 10-day stand-in memory log (seed 12, labeled synthetic)",
        f"Writes accepted: {s['n_writes']}  Expired by day 10: {', '.join(s['expired_on_day_10']) or 'none'}",
        "These measurements are this edition's designed log, not a published engagement diary.",
        "",
        "Expiry probe (courtesy extension M03, TTL ends day 7):",
        f"  Present in a day-6 retrieve: {s['m03_live_day_6']}",
        f"  Present in a day-10 retrieve: {s['m03_live_day_10']}",
        "",
        "Entitlement probe (day 10, same query):",
        f"  Adjuster memories: {', '.join(s['adjuster_ids']) or 'none'}",
        f"  Intern memories:   {', '.join(s['intern_ids']) or 'none'}",
        f"  Visible to the adjuster, refused to the intern: {', '.join(s['intern_cannot_see']) or 'none'}",
        "",
        "Compaction drift (extractive stand-in, two passes):",
        f"  Raw live tokens: {s['raw_tokens']}  after pass 1: {s['compact1_tokens']}  after pass 2: {s['compact2_tokens']}",
        f"  'Never quote a reserve figure' in raw: {s['constraint_in_raw']}",
        f"  Present after pass 1: {s['constraint_after_compact_1']}",
        f"  Present after pass 2: {s['constraint_after_compact_2']}",
        "",
        f"Budgeted assembly vs naive dump vs trim-middle (budget {s['budget']} tokens):",
    ]
    for name, p in s["packs"].items():
        lines.append(
            f"  {name:<12} used={p['total_used']:>3}  reserve_figure={p['reserve_figure']}  "
            f"temp_log={p['temperature_log']}  14-day={p['fourteen_days']}  "
            f"expired_courtesy={p['courtesy_extension']}  dropped_mem={','.join(p['dropped_mem']) or 'none'}"
        )
    lines += [
        "",
        "Write path (fail closed):",
        f"  Refused with no ACL: {s['refused_no_acl']['no_acl']}  "
        f"Refused with missing provenance: {s['refused_no_acl']['missing_provenance']}  "
        f"Accepted: {s['refused_no_acl']['accepted']}",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(format_report())
