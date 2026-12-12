import hmac
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import get_settings
from app.documents import extract_text
from app.schemas import QueryRequest, QueryResponse
from app.service import RAGService
from app.demo_service import DemoRAGService

@lru_cache
def get_service():
    settings = get_settings()
    mode = settings.effective_rag_mode
    if mode == "demo":
        return DemoRAGService(settings)
    if mode == "live":
        if not settings.providers_configured:
            raise RuntimeError(
                "Live mode requires GOOGLE_API_KEY, PINECONE_API_KEY, and COHERE_API_KEY. "
                "Set RAG_MODE=demo to use the offline workspace until credentials are ready."
            )
        return RAGService(settings)
    raise RuntimeError("RAG_MODE must be demo, live, or auto.")

def require_api_key(x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None):
    settings = get_settings()
    expected = settings.api_key
    if settings.environment.lower() == "production" and expected == "local-demo-key":
        raise HTTPException(status_code=503, detail="Set a unique API_KEY before production.")
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key.")

settings = get_settings()
production = settings.environment.lower() == "production"
limiter = Limiter(key_func=get_remote_address, default_limits=["120/minute"])

app = FastAPI(
    title="Hybrid Search RAG over Internal Docs",
    description="Hybrid retrieval with local demo mode or Gemini, Pinecone, Cohere, RRF, and cited evidence.",
    version="0.3.0",
    docs_url=None if production else "/docs",
    redoc_url=None if production else "/redoc",
    openapi_url=None if production else "/openapi.json",
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.host_list or ["localhost"])
if settings.cors_origin_list:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-API-Key"],
        max_age=600,
    )

@app.middleware("http")
async def request_size_and_security_headers(request: Request, call_next):
    max_bytes = settings.max_request_mb * 1024 * 1024
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > max_bytes:
                return JSONResponse(status_code=413, content={"detail": "Request body is too large."})
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"] = "no-store"
    if production:
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return response

@app.get("/auth/check", dependencies=[Depends(require_api_key)])
def auth_check():
    return {"authenticated": True}

@app.get("/health")
def health():
    mode = settings.effective_rag_mode
    return {
        "status": "ok",
        "service": "hybrid-search-rag",
        "mode": mode,
        "providers_configured": settings.providers_configured,
        "auth_required": True,
        "message": (
            "Offline demo mode is ready; provider keys are optional until you switch to live mode."
            if mode == "demo" else "Live provider mode selected."
        ),
    }

@app.post("/documents", dependencies=[Depends(require_api_key)])
@limiter.limit("5/minute")
async def upload_document(request: Request, file: UploadFile = File(...)):
    content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File exceeds the configured upload limit.")
    try:
        filename = Path((file.filename or "document.txt").replace("\\\\", "/")).name
        text = extract_text(filename, content)
        return get_service().ingest(filename, text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.get("/documents", dependencies=[Depends(require_api_key)])
@limiter.limit("60/minute")
def list_documents(request: Request):
    try:
        return {"documents": get_service().list_documents()}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.delete("/documents/{source_id}", dependencies=[Depends(require_api_key)])
@limiter.limit("10/minute")
def delete_document(request: Request, source_id: str):
    try:
        service = get_service()
        service.delete_document(source_id)
        return {"deleted": True, "source_id": source_id}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.post("/query", response_model=QueryResponse, dependencies=[Depends(require_api_key)])
@limiter.limit("20/minute")
def query_documents(request: Request, payload: QueryRequest):
    try:
        return get_service().query(payload.question, payload.top_k)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"RAG provider request failed: {type(exc).__name__}") from exc
