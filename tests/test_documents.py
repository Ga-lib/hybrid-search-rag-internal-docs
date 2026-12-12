import pytest
from app.documents import extract_text

def test_extracts_markdown():
    assert "hello" in extract_text("notes.md", b"# hello")

def test_rejects_unsupported_file():
    with pytest.raises(ValueError, match="Unsupported"):
        extract_text("notes.exe", b"hello")

def test_rejects_empty_text():
    with pytest.raises(ValueError, match="No extractable text"):
        extract_text("notes.txt", b"  ")
