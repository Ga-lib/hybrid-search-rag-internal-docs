from app.retrieval import BM25Store, reciprocal_rank_fusion, tokenize
from app.verification import render_answer, validate_citations

def test_tokenize_is_case_insensitive():
    assert tokenize("Policy POLICY 2026") == ["policy", "policy", "2026"]

def test_rrf_combines_rankings_and_deduplicates():
    dense = [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}]
    sparse = [{"id": "b", "text": "B"}, {"id": "c", "text": "C"}]
    result = reciprocal_rank_fusion([dense, sparse], k=60)
    assert [item["id"] for item in result] == ["b", "a", "c"]
    assert result[0]["rrf_score"] > result[1]["rrf_score"]

def test_bm25_persists_and_searches(tmp_path):
    path = str(tmp_path / "corpus.json")
    store = BM25Store(path)
    store.upsert([
        {"id": "1", "text": "employee leave policy", "metadata": {"source_id": "s1"}},
        {"id": "2", "text": "database backup procedure", "metadata": {"source_id": "s2"}},
    ])
    assert store.search("leave policy", 2)[0]["id"] == "1"
    reloaded = BM25Store(path)
    assert reloaded.search("backup procedure", 2)[0]["id"] == "2"

def test_delete_source_removes_only_matching_chunks(tmp_path):
    store = BM25Store(str(tmp_path / "corpus.json"))
    store.upsert([
        {"id": "1", "text": "alpha", "metadata": {"source_id": "s1"}},
        {"id": "2", "text": "beta", "metadata": {"source_id": "s2"}},
    ])
    store.delete_source("s1")
    assert set(store.records) == {"2"}

def test_citation_validation_drops_unknown_or_missing_sources():
    items = [
        {"text": "Supported claim", "citations": ["S1", "S99"]},
        {"text": "No citation", "citations": []},
    ]
    result = validate_citations(items, {"S1"})
    assert result == [{"text": "Supported claim", "citations": ["S1"]}]
    assert "[S1]" in render_answer(result)
