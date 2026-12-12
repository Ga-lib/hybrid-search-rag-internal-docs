# Hybrid Search RAG over Internal Docs

A document-search workspace with an offline demo mode and an API-key-ready live RAG pipeline.

## Start immediately — no provider keys required

Default mode is `RAG_MODE=demo`. It runs locally with persistent BM25, local TF-IDF vector retrieval, reciprocal-rank fusion, local reranking, and extractive answers with exact source citations. It seeds three clearly fictional sample policies on first run. Upload PDF, DOCX, Markdown, and TXT documents. The local TF-IDF fallback is lexical vector search, not a neural semantic embedding model; the real semantic embedding pipeline activates in live mode.

~~~bash
cp .env.example .env
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
~~~

Open http://localhost:8000/docs for development API docs. Start the dashboard separately:

~~~bash
cd frontend
npm install
npm run dev
~~~

Open http://localhost:5173. Local demo uses the development-only key `local-demo-key`, prefilled by the dashboard. Change it before any shared environment. Corpus persists at `data/bm25_corpus.json`.

## Docker Compose

~~~bash
cp .env.example .env
docker compose up --build
~~~

Open http://localhost:8080. API: http://localhost:8000. The named Docker volume persists the BM25 corpus.

## Enable the real provider pipeline later

Add credentials in your private environment (never commit them):
- `GOOGLE_API_KEY` — Gemini chat generation and embeddings.
- `PINECONE_API_KEY` — Pinecone vector index.
- `COHERE_API_KEY` — Cohere Rerank.

Then set `RAG_MODE=live` (`auto` uses live only when all three keys are present). For a live frontend build, set `VITE_DEMO_MODE=false` so the dashboard asks for your configured workspace API key instead of preloading the local demo key. The live pipeline uses LangChain chunking, Gemini embeddings, Pinecone vector search, BM25, reciprocal-rank fusion, Cohere reranking, structured Gemini answer segments, citation validation, and a separate evidence-support check.

Create a Pinecone cosine index with dimension 3072, or set `PINECONE_CREATE_INDEX=true`. Re-embed the corpus if you change embedding model or dimension.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health and active mode |
| GET | `/auth/check` | Verify API key |
| POST | `/documents` | Upload and index |
| GET | `/documents` | List documents |
| DELETE | `/documents/{source_id}` | Delete a document |
| POST | `/query` | Hybrid search and cited answer |

Protected endpoints require `X-API-Key`. The default demo key is local-development only; production rejects it.

## Architecture

- Frontend: React, Vite, Lucide, responsive dashboard.
- API: FastAPI, Pydantic, SlowAPI, secure headers, host and CORS allowlists.
- Ingestion: PDF/DOCX/Markdown/TXT extraction and LangChain recursive chunking.
- Demo: local TF-IDF + BM25 + RRF + deterministic extractive citations.
- Live: Gemini embeddings and generation + Pinecone + BM25 + RRF + Cohere Rerank.
- Evidence: source IDs are validated; live claims receive a separate model support check.

## Security boundary

This is a single-workspace prototype, not a multi-tenant production document platform. Do not upload confidential material until identity, tenant/document ACLs, private object storage, malware scanning, shared rate limits, audit logs, backup/restore, and adversarial RAG security tests are implemented. The LLM verifier is a safeguard, not proof of factual correctness.

For production set `ENVIRONMENT=production`, a unique high-entropy `API_KEY`, exact `ALLOWED_HOSTS`, exact `CORS_ORIGINS`, HTTPS, and `RAG_MODE=live`. Keep secrets in the host's secret manager. Never place provider keys in frontend variables.

## Tests
~~~bash
pip install -r requirements-dev.txt
pytest -q
~~~

GitHub Actions tests backend and builds frontend on pushes and pull requests.
