from app.config import Settings
from app.demo_service import DemoRAGService


def make_settings(tmp_path):
    return Settings(rag_mode="demo", bm25_store_path=str(tmp_path / "corpus.json"),
                    demo_seed_samples=False, chunk_size=500, chunk_overlap=50)


def test_demo_mode_ingests_searches_and_cites_exact_source(tmp_path):
    service = DemoRAGService(make_settings(tmp_path))
    created = service.ingest("leave-policy.md",
        "Employees receive 18 days of annual leave each calendar year. "
        "Requests must be submitted five working days before leave begins. "
        "Managers approve requests based on team coverage.")
    assert created["chunks"] >= 1
    result = service.query("How many annual leave days do employees receive?", 5)
    assert result["mode"] == "demo"
    assert result["sources"] and result["segments"]
    assert result["verified"] is True
    assert "18 days of annual leave" in result["answer"]
    assert "[S1]" in result["answer"]


def test_demo_mode_persists_and_deletes_documents(tmp_path):
    settings = make_settings(tmp_path)
    service = DemoRAGService(settings)
    created = service.ingest("security.md", "Multi-factor authentication is required for all admin accounts.")
    reloaded = DemoRAGService(settings)
    assert any(doc["source_id"] == created["source_id"] for doc in reloaded.list_documents())
    reloaded.delete_document(created["source_id"])
    assert all(doc["source_id"] != created["source_id"] for doc in reloaded.list_documents())


def test_demo_mode_returns_safe_no_match_answer(tmp_path):
    result = DemoRAGService(make_settings(tmp_path)).query("What is the lunar launch budget?", 5)
    assert result["sources"] == []
    assert result["segments"] == []
    assert result["verified"] is True


def test_answer_segments_are_whole_single_sentences():
    text = (
        "Annual leave needs manager consent.\n"
        "- The travel budget resets every quarter for each department\n"
        "Travel must be booked through the portal. Receipts are due within thirty days."
    )
    segments = DemoRAGService._extractive_segments("When does the travel budget reset?", [{"text": text}])
    assert [s["text"] for s in segments] == [
        "The travel budget resets every quarter for each department",
        "Travel must be booked through the portal.",
    ]
