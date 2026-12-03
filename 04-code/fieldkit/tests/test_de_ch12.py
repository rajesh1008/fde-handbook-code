"""Definitive Edition Chapter 12: GraphRAG and long-horizon memory stand-in labs."""
from fieldkit.graphrag import (
    EU_ADJUSTER, INTERN, QUERIES, KnowledgeGraph, build_index, evaluate as ev_graph,
    graph_search, passages, vector_search, TODAY,
)
from fieldkit.longmem import (
    CONSTRAINT, ELENA, IRA, MemoryRecord, MemoryStore, WriteRefused, compact,
    evaluate as ev_mem, fact_present, load_log,
)


def test_corpus_sizes():
    assert len(passages()) == 28
    kg = KnowledgeGraph()
    assert len(kg.entities) == 19
    assert len(kg.edges) == 15
    assert len(QUERIES) == 9


def test_index_ingests_all_and_refuses_none():
    idx = build_index()
    assert len(idx.passages) == 28
    assert idx.refused == []


def test_entity_linker_finds_reefer_on_q5():
    kg = KnowledgeGraph()
    q5 = next(q for q in QUERIES if q.qid == "Q5")
    seeds = kg.link(q5.question)
    assert "CLASS-REEFER" in seeds
    assert "JURIS-EU" in seeds


def test_two_hop_reaches_policy_from_reefer():
    kg = KnowledgeGraph()
    one, _ = kg.hop_expand(["CLASS-REEFER"], 1)
    two, _ = kg.hop_expand(["CLASS-REEFER"], 2)
    assert "CODE-DLY-04" in one
    assert "POL-EU-DELAY-v2" in two
    assert "POL-EU-DELAY-v2" not in one or "CODE-DLY-04" in one  # 1-hop may not yet be the policy


def test_ppr_puts_mass_on_seeds_and_neighbors():
    kg = KnowledgeGraph()
    r = kg.ppr(["CLASS-REEFER"])
    assert r["CLASS-REEFER"] > 0
    assert r["CODE-DLY-04"] > r["POL-EU-THEFT-v2"]
    # total mass ~ 1
    assert abs(sum(r.values()) - 1.0) < 1e-6


def test_single_hop_vector_is_perfect_at_k5():
    s = ev_graph(k=5)
    assert s["recall"]["single"]["vector"] == 1.0


def test_multi_hop_graph_beats_vector_at_k5():
    s = ev_graph(k=5)
    assert s["recall"]["multi"]["vector"] < s["recall"]["multi"]["graph-hop2"]
    assert s["recall"]["multi"]["graph-hop2"] == 1.0


def test_unanswerable_gold_is_empty():
    q = next(q for q in QUERIES if q.qid == "Q9")
    assert q.gold == ()


def test_siu_memo_is_an_unauthorized_neighbor_for_eu_adjuster():
    s = ev_graph(k=5)
    assert "P09" in s["leak"]["unauthorized_neighbors"]
    # pre-filter must not return it
    assert "P09" not in s["leak"]["pre_hits"]


def test_stale_passage_appears_only_when_lifecycle_is_off():
    s = ev_graph(k=5)
    assert "P03" in s["stale"]["graph_superseded_in_pool"]
    idx = build_index()
    kg = KnowledgeGraph()
    q1 = next(q for q in QUERIES if q.qid == "Q1")
    live = graph_search(idx, kg, q1.question, EU_ADJUSTER, k=10, hops=2, as_of=TODAY, lifecycle=True)
    assert "P03" not in live.hits
    assert "P01" in live.hits


def test_intern_cannot_read_siu_or_most_policies():
    idx = build_index()
    hits = vector_search(idx, "filing window delayed cargo EU", INTERN, k=10)
    pids = set(hits.hits)
    assert "P01" not in pids  # EU policy is eu_adjuster only
    assert "P09" not in pids


def test_memory_write_refuses_missing_acl_and_provenance():
    s = ev_mem()
    assert s["refused_no_acl"]["no_acl"] == 1
    assert s["refused_no_acl"]["missing_provenance"] == 1
    assert s["refused_no_acl"]["accepted"] == 0


def test_courtesy_extension_expires_before_day_10():
    s = ev_mem()
    assert s["m03_live_day_6"] is True
    assert s["m03_live_day_10"] is False
    assert "M03" in s["expired_on_day_10"]


def test_intern_is_refused_adjuster_only_memories():
    s = ev_mem()
    assert "M02" in s["intern_cannot_see"]  # the reserve-figure constraint
    assert "M02" not in s["intern_ids"]
    assert "M01" in s["intern_ids"]  # shared semantic memory


def test_compaction_drops_the_reserve_constraint():
    s = ev_mem()
    assert s["constraint_in_raw"] is True
    assert s["constraint_after_compact_2"] is False


def test_budgeted_pack_keeps_constraint_fifo_may_drop_it():
    s = ev_mem()
    packs = s["packs"]
    assert packs["budgeted"]["courtesy_extension"] is False
    assert packs["budgeted-fifo"]["courtesy_extension"] is False
    assert packs["naive"]["courtesy_extension"] is False
    assert packs["trim-middle"]["courtesy_extension"] is False
    assert packs["budgeted"]["reserve_figure"] is True
    # A kind-unaware fill or a second compaction pass drops the standing constraint.
    assert (not packs["budgeted-fifo"]["reserve_figure"]) or (not s["constraint_after_compact_2"])


def test_twelve_writes_accepted():
    store = load_log(10)
    assert store.writes == 12
