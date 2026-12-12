from fastapi.testclient import TestClient

from app.main import app, get_service

client = TestClient(app)
HEADERS = {"X-API-Key": "local-demo-key"}


def test_demo_api_is_usable_without_provider_credentials():
    get_service.cache_clear()
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["mode"] == "demo"
    assert health.json()["providers_configured"] is False

    auth = client.get("/auth/check", headers=HEADERS)
    assert auth.status_code == 200

    docs = client.get("/documents", headers=HEADERS)
    assert docs.status_code == 200
    assert len(docs.json()["documents"]) >= 3

    response = client.post(
        "/query",
        headers=HEADERS,
        json={"question": "How many annual leave days do employees receive?", "top_k": 5},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["sources"]
    assert body["segments"]
    assert body["verified"] is True
    assert "18 working days" in body["answer"] or "18 days" in body["answer"]
