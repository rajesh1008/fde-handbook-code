"""fieldkit (Chapter 12): graph-guided retrieval vs a lexical/vector baseline.

The corpus is a deterministic stand-in freight-policy library built for this edition.
It is not a Caldwell, Pennant or Greystone extract, and the scores are not a
replication of Microsoft GraphRAG or of any published benchmark.

Graph-guided retrieval here is entity linking plus hop expansion or Personalized
PageRank, then the same permission and lifecycle filters fieldkit.retrieval already
enforces, then hybrid ranking. Community-summary (global) GraphRAG is discussed
in the chapter and is not executed in this module: there is no language model.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from fieldkit.retrieval import Index, Passage, Principal, tokens

SEED = 12
TODAY = 180


# ---------------------------------------------------------------------------
# Stand-in corpus (deterministic; labeled synthetic)
# ---------------------------------------------------------------------------

# groups: eu_adjuster, us_adjuster, siu, intern
_EU = frozenset({"eu_adjuster"})
_US = frozenset({"us_adjuster"})
_BOTH = frozenset({"eu_adjuster", "us_adjuster"})
_SIU = frozenset({"siu"})
_INT = frozenset({"intern", "eu_adjuster"})  # intern shares a few public desk notes

# (pid, doc_id, version, section, text, acl, effective_from, state, superseded_by, superseded_on)
# Day 0 = library open; v1 EU delay superseded on day 90; today = 180.
_PASSAGES: list[tuple] = [
    ("P01", "POL-EU-DELAY", "v2", "1",
     "Delayed cargo at an EU desk is governed by POL-EU-DELAY v2. The filing window is 14 days from notice of delay.",
     _EU, 90, "current", None, None),
    ("P02", "POL-EU-DELAY", "v2", "2",
     "A delay claim on refrigerated cargo requires the voyage temperature log. Without the log, reserve the cause code and do not close the file.",
     _EU, 90, "current", None, None),
    ("P03", "POL-EU-DELAY", "v1", "1",
     "Delayed cargo at an EU desk is governed by POL-EU-DELAY v1. The filing window is 21 days from notice of delay.",
     _EU, 0, "superseded", "POL-EU-DELAY v2", 90),
    ("P04", "POL-US-DELAY", "v1", "1",
     "Delayed cargo at a US desk is governed by POL-US-DELAY v1. The filing window is 10 days from notice of delay.",
     _US, 0, "current", None, None),
    ("P05", "CLASS-REEFER", "v1", "1",
     "Refrigerated cargo is cargo class REEFER. Delay claims on REEFER cargo are coded DLY-04.",
     _BOTH, 0, "current", None, None),
    ("P06", "CODE-DLY-04", "v1", "1",
     "Claim code DLY-04 applies to delayed refrigerated cargo. The governing EU policy family is POL-EU-DELAY.",
     _EU, 0, "current", None, None),
    ("P07", "CODE-WL-07", "v1", "1",
     "Water-loss claims use code WL-07. The current EU water-loss rule sits in POL-EU-WL section 3.",
     _EU, 0, "current", None, None),
    ("P08", "POL-EU-WL", "v3", "3",
     "On an EU water-loss claim the cause code may not stay blank after first review. POL-EU-WL v3 is current.",
     _EU, 60, "current", None, None),
    ("P09", "MEMO-SIU-REEFER", "v1", "1",
     "SIU pattern note: inflated temperature-log gaps on REEFER claims at Rotterdam. This memo is SIU-only.",
     _SIU, 100, "current", None, None),
    ("P10", "CLASS-DRY", "v1", "1",
     "Dry cargo is cargo class DRY. Delay claims on DRY cargo are coded DLY-01 and do not require a temperature log.",
     _BOTH, 0, "current", None, None),
    ("P11", "CODE-DLY-01", "v1", "1",
     "Claim code DLY-01 applies to delayed dry cargo. The governing EU policy family is POL-EU-DELAY.",
     _EU, 0, "current", None, None),
    ("P12", "POL-EU-DELAY", "v2", "3",
     "A late filing under POL-EU-DELAY v2 is accepted only with a documented notice date. Courtesy extensions are withdrawn.",
     _EU, 90, "current", None, None),
    ("P13", "DESK-NOTE-EU", "v1", "1",
     "EU desk hours and the general intake queue. This note does not name a filing window or a cargo class.",
     _INT, 0, "current", None, None),
    ("P14", "POL-EU-THEFT", "v2", "1",
     "Theft claims at an EU desk are governed by POL-EU-THEFT v2. The filing window is 7 days from discovery.",
     _EU, 40, "current", None, None),
    ("P15", "CODE-TH-02", "v1", "1",
     "Claim code TH-02 applies to theft of cargo in transit. The governing EU policy family is POL-EU-THEFT.",
     _EU, 0, "current", None, None),
    ("P16", "CLASS-REEFER", "v1", "2",
     "REEFER cargo must run a continuous temperature log. A gap longer than four hours is a handling exception, not by itself a claim.",
     _BOTH, 0, "current", None, None),
    ("P17", "POL-US-DELAY", "v1", "2",
     "A US delay claim does not require a temperature log unless the bill of lading names REEFER service.",
     _US, 0, "current", None, None),
    ("P18", "MEMO-SIU-THEFT", "v1", "1",
     "SIU pattern note: staged theft marks on seal photographs. This memo is SIU-only and is not a policy.",
     _SIU, 80, "current", None, None),
    ("P19", "POL-EU-WL", "v2", "3",
     "On an EU water-loss claim the cause code may stay blank until field inspection. POL-EU-WL v2 is superseded.",
     _EU, 0, "superseded", "POL-EU-WL v3", 60),
    ("P20", "GLOSSARY", "v1", "1",
     "Notice of delay means the first written advice that a consignment will not arrive on the booked date.",
     _BOTH, 0, "current", None, None),
    ("P21", "POL-EU-DELAY", "v2", "4",
     "POL-EU-DELAY v2 applies in EU jurisdictions only. US desks use POL-US-DELAY. Do not mix the filing windows.",
     _EU, 90, "current", None, None),
    ("P22", "CODE-DLY-04", "v1", "2",
     "DLY-04 files are not closed without the temperature log or a signed statement that the log could not be recovered.",
     _EU, 0, "current", None, None),
    ("P23", "DESK-NOTE-US", "v1", "1",
     "US desk intake hours and the holiday calendar. This note does not name a filing window.",
     _US, 0, "current", None, None),
    ("P24", "POL-EU-THEFT", "v2", "2",
     "A theft claim requires the seal photograph and the exception report from the receiving depot.",
     _EU, 40, "current", None, None),
    ("P25", "CLASS-HAZMAT", "v1", "1",
     "Hazardous cargo is cargo class HAZMAT. Delay claims on HAZMAT cargo are coded DLY-09 and require the dangerous-goods declaration.",
     _BOTH, 20, "current", None, None),
    ("P26", "CODE-DLY-09", "v1", "1",
     "Claim code DLY-09 applies to delayed hazardous cargo. The governing EU policy family is POL-EU-DELAY.",
     _EU, 20, "current", None, None),
    ("P27", "POL-EU-DELAY", "v2", "5",
     "For hazardous cargo delayed at an EU desk, attach the dangerous-goods declaration to the DLY-09 file before first review.",
     _EU, 90, "current", None, None),
    ("P28", "OPEN-QUESTION", "v1", "1",
     "This stand-in library has no passage on livestocks or on passenger delay. Questions about those topics are unanswerable here.",
     _BOTH, 0, "current", None, None),
]


# Entity table: name, typ, aliases, passage ids
_ENTITIES: list[tuple[str, str, tuple[str, ...], tuple[str, ...]]] = [
    ("POL-EU-DELAY-v2", "policy", ("pol-eu-delay v2", "pol-eu-delay", "eu delay policy"),
     ("P01", "P02", "P12", "P21", "P27")),
    ("POL-EU-DELAY-v1", "policy", ("pol-eu-delay v1",),
     ("P03",)),
    ("POL-US-DELAY-v1", "policy", ("pol-us-delay", "us delay policy"),
     ("P04", "P17")),
    ("POL-EU-WL-v3", "policy", ("pol-eu-wl v3", "pol-eu-wl", "eu water-loss"),
     ("P08",)),
    ("POL-EU-WL-v2", "policy", ("pol-eu-wl v2",),
     ("P19",)),
    ("POL-EU-THEFT-v2", "policy", ("pol-eu-theft", "eu theft policy"),
     ("P14", "P24")),
    ("CLASS-REEFER", "class", ("reefer", "refrigerated cargo", "refrigerated container", "refrigerated"),
     ("P05", "P16")),
    ("CLASS-DRY", "class", ("dry cargo", "class dry"),
     ("P10",)),
    ("CLASS-HAZMAT", "class", ("hazmat", "hazardous cargo", "dangerous goods"),
     ("P25",)),
    ("CODE-DLY-04", "code", ("dly-04", "claim code dly-04"),
     ("P06", "P22")),
    ("CODE-DLY-01", "code", ("dly-01",),
     ("P11",)),
    ("CODE-DLY-09", "code", ("dly-09",),
     ("P26",)),
    ("CODE-WL-07", "code", ("wl-07", "water-loss"),
     ("P07",)),
    ("CODE-TH-02", "code", ("th-02", "theft claim", "theft of cargo", "theft"),
     ("P15",)),
    ("JURIS-EU", "jurisdiction", ("eu desk", "eu jurisdiction", "european"),
     ("P01", "P21")),
    ("JURIS-US", "jurisdiction", ("us desk", "united states"),
     ("P04", "P23")),
    ("MEMO-SIU-REEFER", "memo", ("siu pattern", "rotterdam"),
     ("P09",)),
    ("MEMO-SIU-THEFT", "memo", ("seal photographs",),
     ("P18",)),
    ("GLOSSARY-NOTICE", "glossary", ("notice of delay",),
     ("P20",)),
]

# Typed edges: (src, rel, dst)
_EDGES: list[tuple[str, str, str]] = [
    ("POL-EU-DELAY-v2", "SUPERSEDES", "POL-EU-DELAY-v1"),
    ("POL-EU-WL-v3", "SUPERSEDES", "POL-EU-WL-v2"),
    ("CLASS-REEFER", "CODED_AS", "CODE-DLY-04"),
    ("CLASS-DRY", "CODED_AS", "CODE-DLY-01"),
    ("CLASS-HAZMAT", "CODED_AS", "CODE-DLY-09"),
    ("CODE-DLY-04", "GOVERNED_BY", "POL-EU-DELAY-v2"),
    ("CODE-DLY-01", "GOVERNED_BY", "POL-EU-DELAY-v2"),
    ("CODE-DLY-09", "GOVERNED_BY", "POL-EU-DELAY-v2"),
    ("CODE-WL-07", "GOVERNED_BY", "POL-EU-WL-v3"),
    ("CODE-TH-02", "GOVERNED_BY", "POL-EU-THEFT-v2"),
    ("POL-EU-DELAY-v2", "APPLIES_IN", "JURIS-EU"),
    ("POL-US-DELAY-v1", "APPLIES_IN", "JURIS-US"),
    ("CLASS-REEFER", "MENTIONED_IN", "MEMO-SIU-REEFER"),
    ("CODE-TH-02", "MENTIONED_IN", "MEMO-SIU-THEFT"),
    ("POL-EU-DELAY-v2", "DEFINES", "GLOSSARY-NOTICE"),
]


@dataclass(frozen=True)
class Entity:
    name: str
    typ: str
    aliases: tuple[str, ...]
    passages: tuple[str, ...]


@dataclass(frozen=True)
class Edge:
    src: str
    rel: str
    dst: str


@dataclass
class GraphQuery:
    qid: str
    question: str
    gold: tuple[str, ...]
    hops: int  # 1 = single-hop, >=2 = multi-hop
    category: str
    notes: str = ""


# Designed so vector/hybrid top-5 misses at least one gold passage on every multi-hop
# question, while 2-hop graph recovery of the gold set is possible after ACL+lifecycle.
QUERIES: tuple[GraphQuery, ...] = (
    GraphQuery("Q1", "What is the filing window for delayed cargo at an EU desk under the current policy?",
               ("P01",), 1, "single", "Current 14-day window is in P01; v1 21-day window is superseded."),
    GraphQuery("Q2", "May the cause code stay blank after first review on an EU water-loss claim?",
               ("P08",), 1, "single", "Current rule is P08; superseded P19 says the opposite."),
    GraphQuery("Q3", "What is the filing window for a theft claim at an EU desk?",
               ("P14",), 1, "single"),
    GraphQuery("Q4", "What does notice of delay mean in this library?",
               ("P20",), 1, "single"),
    GraphQuery("Q5",
               "A delayed refrigerated container has arrived at the EU desk. Which current policy governs the file, and what extra evidence does that policy require?",
               ("P01", "P02"), 2, "multi",
               "Path: REEFER → DLY-04 → POL-EU-DELAY-v2, then the temperature-log rule in P02."),
    GraphQuery("Q6",
               "What claim code is used for a delayed reefer, and which EU policy family governs that code?",
               ("P05", "P06"), 2, "multi"),
    GraphQuery("Q7",
               "Hazardous cargo is delayed at an EU desk. Which claim code applies, and what declaration must be attached before first review?",
               ("P26", "P27"), 2, "multi"),
    GraphQuery("Q8",
               "For delayed dry cargo at an EU desk, which code applies and is a temperature log required?",
               ("P10", "P11"), 2, "multi"),
    GraphQuery("Q9",
               "What is the filing window for passenger delay in this library?",
               (), 1, "unanswerable",
               "P28 says the topic is absent; gold is empty."),
)


EU_ADJUSTER = Principal("elena", frozenset({"eu_adjuster"}))
US_ADJUSTER = Principal("ulrich", frozenset({"us_adjuster"}))
SIU = Principal("sara", frozenset({"siu"}))
INTERN = Principal("ira", frozenset({"intern"}))


def passages() -> list[Passage]:
    out = []
    for row in _PASSAGES:
        pid, doc, ver, sec, text, acl, eff, state, by, on = row
        out.append(Passage(pid, doc, ver, sec, text, acl, eff, state, by, on, owner="library"))
    return out


def entities() -> dict[str, Entity]:
    return {n: Entity(n, typ, als, pids) for n, typ, als, pids in _ENTITIES}


def edges() -> list[Edge]:
    return [Edge(*e) for e in _EDGES]


def token_count(text: str) -> int:
    return max(1, len(tokens(text)))


def standin_embed(text: str) -> dict[str, float]:
    """Deterministic hashed-unigram stand-in; not a customer gateway model."""
    v: dict[str, float] = {}
    toks = tokens(text)
    for i, tok in enumerate(toks):
        v[tok] = v.get(tok, 0.0) + 1.0
        if i + 1 < len(toks):
            bg = tok + "_" + toks[i + 1]
            v[bg] = v.get(bg, 0.0) + 0.5
    return v


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------

class KnowledgeGraph:
    def __init__(self, ents: dict[str, Entity] | None = None, eds: list[Edge] | None = None):
        self.entities = ents or entities()
        self.edges = eds or edges()
        self.adj: dict[str, list[tuple[str, str]]] = defaultdict(list)  # name -> [(rel, neighbor)]
        for e in self.edges:
            self.adj[e.src].append((e.rel, e.dst))
            # undirected expansion for retrieval (typed edge is kept)
            self.adj[e.dst].append((e.rel + "_INV", e.src))
        self.alias_index: list[tuple[str, str]] = []
        for ent in self.entities.values():
            for a in (ent.name.lower(),) + ent.aliases:
                self.alias_index.append((a, ent.name))
        self.alias_index.sort(key=lambda kv: -len(kv[0]))

    def link(self, query: str) -> list[str]:
        """Longest-alias entity linker; deterministic, no model."""
        q = query.lower()
        found = []
        seen = set()
        for alias, name in self.alias_index:
            if alias in q and name not in seen:
                found.append(name)
                seen.add(name)
        return found

    def hop_expand(self, seeds: list[str], k: int) -> tuple[set[str], list[tuple[str, str, str]]]:
        """k-hop neighborhood and the edges traversed (for audit)."""
        seen = set(seeds)
        frontier = list(seeds)
        traversed = []
        for _ in range(k):
            nxt = []
            for u in frontier:
                for rel, v in self.adj.get(u, []):
                    traversed.append((u, rel, v))
                    if v not in seen:
                        seen.add(v)
                        nxt.append(v)
            frontier = nxt
        return seen, traversed

    def ppr(self, seeds: list[str], alpha: float = 0.85, iters: int = 20, eps: float = 1e-9) -> dict[str, float]:
        """Personalized PageRank. r = α W r + (1-α) s, seeds uniform on S.

        W is the row-normalized undirected adjacency. Isolated seeds keep mass on themselves.
        """
        nodes = list(self.entities)
        if not nodes:
            return {}
        idx = {n: i for i, n in enumerate(nodes)}
        n = len(nodes)
        # row-stochastic W: W[i][j] = 1/deg(i) if edge i->j
        W = [[0.0] * n for _ in range(n)]
        for u in nodes:
            nbrs = [v for _, v in self.adj.get(u, []) if v in idx]
            if not nbrs:
                W[idx[u]][idx[u]] = 1.0
                continue
            w = 1.0 / len(nbrs)
            for v in nbrs:
                W[idx[u]][idx[v]] += w
        s = [0.0] * n
        usable = [x for x in seeds if x in idx]
        if not usable:
            return {n: 0.0 for n in nodes}
        for x in usable:
            s[idx[x]] += 1.0 / len(usable)
        r = list(s)
        for _ in range(iters):
            new = [0.0] * n
            for i in range(n):
                acc = 0.0
                # r' = α W^T r  if we want column-stochastic on the right;
                # with row-stochastic W, the standard walk is r' = α r W.
                for j in range(n):
                    acc += r[j] * W[j][i]
                new[i] = alpha * acc + (1.0 - alpha) * s[i]
            if sum(abs(new[i] - r[i]) for i in range(n)) < eps:
                r = new
                break
            r = new
        return {nodes[i]: r[i] for i in range(n)}


# ---------------------------------------------------------------------------
# Retrieval comparison
# ---------------------------------------------------------------------------

def build_index(ps: list[Passage] | None = None) -> Index:
    idx = Index(embed=standin_embed)
    recs = []
    for p in (ps or passages()):
        recs.append(dict(pid=p.pid, doc_id=p.doc_id, version=p.version, section=p.section,
                         text=p.text, acl=p.acl, effective_from=p.effective_from,
                         state=p.state, superseded_by=p.superseded_by,
                         superseded_on=p.superseded_on, owner=p.owner))
    # retrieval.Index.ingest expects these keys — check ingest signature
    idx.ingest(recs, day=TODAY)
    return idx


@dataclass
class RunResult:
    qid: str
    method: str
    hits: list[str]
    scores: list[float]
    recall: float
    tokens: int
    seeds: list[str]
    expanded: list[str]
    unauthorized_neighbors: list[str]
    leaked_if_post: list[str]
    superseded_in_pool: list[str]


def _recall(hits: list[str], gold: tuple[str, ...]) -> float:
    if not gold:
        return 1.0 if not hits else 0.0  # unanswerable: empty is perfect; any hit is a miss
    return len(set(hits) & set(gold)) / len(set(gold))


def _passages_for(names: list[str], kg: KnowledgeGraph) -> list[str]:
    pids = []
    seen = set()
    for n in names:
        ent = kg.entities.get(n)
        if not ent:
            continue
        for pid in ent.passages:
            if pid not in seen:
                pids.append(pid)
                seen.add(pid)
    return pids


def _seed_boost(ranked, seed_pids, lam: float = 0.02):
    """Add a small deterministic bonus to passages attached to linked seed entities."""
    boost = set(seed_pids)
    out = [(pid, s + (lam if pid in boost else 0.0)) for pid, s in ranked]
    return sorted(out, key=lambda kv: (-kv[1], kv[0]))


def _unauthorized(pids: list[str], who: Principal, index: Index) -> list[str]:
    out = []
    for pid in pids:
        p = index.passages.get(pid)
        if p is not None and not who.can_read(p):
            out.append(pid)
    return out


def vector_search(index: Index, query: str, who: Principal, k: int = 5,
                  as_of: int = TODAY, acl: str = "pre", lifecycle: bool = True,
                  mode: str = "hybrid") -> RunResult:
    hits = index.search(query, who, k=k, mode=mode, as_of=as_of, acl=acl, lifecycle=lifecycle)
    pids = [p.pid for p, _ in hits]
    scores = [s for _, s in hits]
    leaked = []
    if acl == "post":
        # already filtered; report what a 'none' then cut would have leaked
        raw = index.search(query, who, k=k, mode=mode, as_of=as_of, acl="none", lifecycle=lifecycle)
        leaked = [p.pid for p, _ in raw if not who.can_read(p)]
    toks = sum(token_count(p.text) for p, _ in hits)
    return RunResult("", "vector-" + mode, pids, scores, 0.0, toks, [], [], [], leaked, [])


def graph_search(index: Index, kg: KnowledgeGraph, query: str, who: Principal,
                 k: int = 5, hops: int = 2, method: str = "hop",
                 as_of: int = TODAY, acl: str = "pre", lifecycle: bool = True,
                 alpha: float = 0.85) -> RunResult:
    seeds = kg.link(query)
    if method == "ppr":
        ranks = kg.ppr(seeds, alpha=alpha)
        # keep entities with mass above a small floor, plus seeds
        floor = 1.0 / max(4, len(kg.entities) * 4)
        expanded = [n for n, r in sorted(ranks.items(), key=lambda kv: (-kv[1], kv[0])) if r >= floor or n in seeds]
        traversed = []
        _, traversed = kg.hop_expand(seeds, hops)  # audit the 2-hop edges anyway
    else:
        expanded_set, traversed = kg.hop_expand(seeds, hops)
        expanded = [n for n in seeds] + [n for n in expanded_set if n not in seeds]

    candidate_pids = _passages_for(expanded, kg)
    unauth = _unauthorized(candidate_pids, who, index)
    superseded = [pid for pid in candidate_pids
                  if pid in index.passages and not index.passages[pid].valid_on(as_of if lifecycle else None)
                  and index.passages[pid].state == "superseded"]

    pool = list(candidate_pids)
    if lifecycle:
        pool = [pid for pid in pool if pid in index.passages and index.passages[pid].valid_on(as_of)]
    leaked_if_post = []
    if acl == "pre":
        leaked_if_post = [pid for pid in pool if not who.can_read(index.passages[pid])]
        pool = [pid for pid in pool if who.can_read(index.passages[pid])]
    elif acl == "post":
        # rank first (on the unfiltered pool), then drop — the failure mode
        ranked_all = _seed_boost(index.rank(query, [pid for pid in pool if pid in index.passages]),
                                _passages_for(seeds, kg))
        leaked_if_post = [pid for pid, _ in ranked_all[:k] if not who.can_read(index.passages[pid])]
        ranked = [(pid, s) for pid, s in ranked_all if who.can_read(index.passages[pid])]
        hits = ranked[:k]
        pids = [p for p, _ in hits]
        scores = [s for _, s in hits]
        toks = sum(token_count(index.passages[p].text) for p in pids)
        return RunResult("", f"graph-{method}{hops}", pids, scores, 0.0, toks,
                         seeds, expanded, unauth, leaked_if_post, superseded)

    ranked = _seed_boost(index.rank(query, [pid for pid in pool if pid in index.passages]),
                         _passages_for(seeds, kg))
    hits = ranked[:k]
    pids = [p for p, _ in hits]
    scores = [s for _, s in hits]
    toks = sum(token_count(index.passages[p].text) for p in pids)
    return RunResult("", f"graph-{method}{hops}", pids, scores, 0.0, toks,
                     seeds, expanded, unauth, leaked_if_post, superseded)


def evaluate(k: int = 5, who: Principal | None = None, as_of: int = TODAY) -> dict:
    """Compare hybrid vector, 1-hop, 2-hop and PPR on the stand-in questions."""
    who = who or EU_ADJUSTER
    idx = build_index()
    kg = KnowledgeGraph()
    rows = []
    for q in QUERIES:
        for method, fn in (
            ("vector", lambda qq: vector_search(idx, qq, who, k=k, as_of=as_of)),
            ("graph-hop1", lambda qq: graph_search(idx, kg, qq, who, k=k, hops=1, method="hop", as_of=as_of)),
            ("graph-hop2", lambda qq: graph_search(idx, kg, qq, who, k=k, hops=2, method="hop", as_of=as_of)),
            ("graph-ppr", lambda qq: graph_search(idx, kg, qq, who, k=k, hops=2, method="ppr", as_of=as_of)),
        ):
            r = fn(q.question)
            r.qid = q.qid
            r.method = method
            r.recall = _recall(r.hits, q.gold)
            rows.append((q, r))
    def avg(cat, method):
        sel = [r for q, r in rows if q.category == cat and r.method == method]
        if not sel:
            return None
        return sum(x.recall for x in sel) / len(sel)

    methods = ("vector", "graph-hop1", "graph-hop2", "graph-ppr")
    summary = {
        "k": k,
        "n_passages": len(idx.passages),
        "n_entities": len(kg.entities),
        "n_edges": len(kg.edges),
        "n_questions": len(QUERIES),
        "recall": {cat: {m: avg(cat, m) for m in methods} for cat in ("single", "multi", "unanswerable")},
        "rows": rows,
    }
    # leak probe: Q5 expansion under EU adjuster, post-filter vs pre-filter
    q5 = next(q for q in QUERIES if q.qid == "Q5")
    pre = graph_search(idx, kg, q5.question, who, k=k, hops=2, method="hop", as_of=as_of, acl="pre")
    post = graph_search(idx, kg, q5.question, who, k=k, hops=2, method="hop", as_of=as_of, acl="post")
    rotterdam_q = q5.question + " The file mentions Rotterdam."
    post_r = graph_search(idx, kg, rotterdam_q, who, k=k, hops=2, method="hop", as_of=as_of, acl="post")
    summary["leak"] = {
        "unauthorized_neighbors": pre.unauthorized_neighbors,
        "leaked_if_ranked_then_filtered": post.leaked_if_post,
        "leaked_if_rotterdam_wording": post_r.leaked_if_post,
        "pre_hits": pre.hits,
        "post_hits": post.hits,
    }
    # superseded path: lifecycle off on Q1 should surface P03
    stale = vector_search(idx, q5.question if False else QUERIES[0].question, who, k=k, as_of=as_of, lifecycle=False)
    stale_graph = graph_search(idx, kg, QUERIES[0].question, who, k=10, hops=2, as_of=as_of, lifecycle=False)
    summary["stale"] = {
        "vector_hits_include_P03": "P03" in stale.hits,
        "graph_hits_include_P03": "P03" in stale_graph.hits,
        "graph_superseded_in_pool": stale_graph.superseded_in_pool,
    }
    return summary


def format_report(summary: dict | None = None) -> str:
    s = summary or evaluate()
    lines = [
        "fieldkit.graphrag — stand-in freight-policy library (seed 12, labeled synthetic)",
        f"Passages: {s['n_passages']}  Entities: {s['n_entities']}  Typed edges: {s['n_edges']}  "
        f"Questions: {s['n_questions']}  k: {s['k']}",
        "These scores are this edition's designed corpus, not a published benchmark.",
        "",
        f"{'category':<14} {'vector':>8} {'hop-1':>8} {'hop-2':>8} {'PPR':>8}   (recall@{s['k']})",
    ]
    for cat in ("single", "multi", "unanswerable"):
        rec = s["recall"][cat]
        def fmt(x):
            return "   n/a" if x is None else f"{x:8.2f}"
        lines.append(f"{cat:<14}{fmt(rec['vector'])}{fmt(rec['graph-hop1'])}{fmt(rec['graph-hop2'])}{fmt(rec['graph-ppr'])}")
    lines += ["", "Per-question hits:"]
    for q, r in s["rows"]:
        if r.method not in ("vector", "graph-hop2"):
            continue
        gold = ",".join(q.gold) or "∅"
        hits = ",".join(r.hits) or "∅"
        lines.append(f"  {q.qid} {r.method:<11} recall={r.recall:.2f}  gold={gold}  hits={hits}  tokens={r.tokens}"
                     + (f"  seeds={','.join(r.seeds)}" if r.seeds else ""))
    leak = s["leak"]
    lines += [
        "",
        "Failure mode — unauthorized neighbor (Q5, 2-hop, EU adjuster):",
        f"  Unauthorized passages touching the expanded nodes: {','.join(leak['unauthorized_neighbors']) or 'none'}",
        f"  Leaked into top-{s['k']} if rank-then-filter (Q5 wording): {','.join(leak['leaked_if_ranked_then_filtered']) or 'none'}",
        f"  Leaked into top-{s['k']} if rank-then-filter (Q5 + Rotterdam): {','.join(leak['leaked_if_rotterdam_wording']) or 'none'}",
        f"  Pre-filter hits: {','.join(leak['pre_hits'])}",
        "",
        "Failure mode — stale edge (Q1, lifecycle off):",
        f"  Superseded P03 (21-day window) in vector top-k: {s['stale']['vector_hits_include_P03']}",
        f"  Superseded P03 in graph top-k: {s['stale']['graph_hits_include_P03']}",
        f"  Superseded passages in the unfiltered graph pool: {','.join(s['stale']['graph_superseded_in_pool']) or 'none'}",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(format_report())
