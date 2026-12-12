from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile, status

from app.config import get_settings
from app.documents import extract_text
from app.schemas import QueryRequest, QueryResponse
from app.service import RAGService

@lru_cache
def get_service() -> RAGService:
    return RAGService(get_settings())

def require_api_key(x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None):
    expected = get_settings().api_key
    if expected == "change-me":
        raise HTTPException(status_code=503, detail="Set a strong API_KEY before using protected endpoints.")
    if not x_api_key or x_api_key != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key.")

app = FastAPI(
    title="Hybrid Search RAG over Internal Docs",
    description="Hybrid retrieval with RRF, Cohere reranking, citations, and evidence verification.",
    version="0.1.0",
)

@app.get("/health")
def health():
    settings = get_settings()
    configured = all([settings.google_api_key, settings.pinecone_api_key, settings.cohere_api_key])
    return {"status": "ok", "service": "hybrid-search-rag", "providers_configured": configured}

@app.post("/documents", dependencies=[Depends(require_api_key)])
async def upload_document(file: UploadFile = File(...)):
    settings = get_settings()
    content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File exceeds the configured upload limit.")
    try:
        text = extract_text(file.filename or "document.txt", content)
        return get_service().ingest(Path(file.filename or "document.txt").name, text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/documents", dependencies=[Depends(require_api_key)])
def list_documents():
    try:
        return {"documents": get_service().list_documents()}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.delete("/documents/{source_id}", dependencies=[Depends(require_api_key)])
def delete_document(source_id: str):
    try:
        service = get_service()
        service.delete_document(source_id)
        return {"deleted": True, "source_id": source_id}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.post("/query", response_model=QueryResponse, dependencies=[Depends(require_api_key)])
def query_documents(request: QueryRequest):
    try:
        return get_service().query(request.question, request.top_k)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RAG provider request failed: {type(exc).__name__}") from exc
