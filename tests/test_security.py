import pytest
from fastapi.testclient import TestClient

from app.documents import extract_text
from app.main import app
from app.schemas import QueryRequest

client = TestClient(app)

def test_pdf_extension_requires_pdf_signature():
    with pytest.raises(ValueError, match="does not match"):
        extract_text("fake.pdf", b"not a pdf")

def test_docx_extension_requires_zip_signature():
    with pytest.raises(ValueError, match="does not match"):
        extract_text("fake.docx", b"not a docx")

def test_text_rejects_binary_nul_bytes():
    with pytest.raises(ValueError, match="Binary content"):
        extract_text("fake.txt", b"hello\x00world")

def test_query_rejects_unexpected_fields():
    with pytest.raises(Exception):
        QueryRequest(question="policy", is_admin=True)

def test_protected_route_rejects_invalid_api_key():
    response = client.get("/auth/check", headers={"X-API-Key": "definitely-not-the-key"})
    assert response.status_code == 401

def test_health_response_has_security_headers():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"
