# Hybrid Search RAG over Internal Docs

A document-search workspace with an offline demo mode and an API-key-ready live RAG pipeline.

## Start immediately — no provider keys required

The default mode is `RAG_MODE=demo`. It runs locally with persistent BM25, local TF-IDF vector retrieval, reciprocal-rank fusion, local reranking, and extractive answers with exact source citations. It seeds three clearly fictional sample policies on first run. You can upload PDF, DOCX, Markdown, and TXT documents.

~~~bash
cp .env.example .env
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
~~~

Open http://localhost:8000/docs for the development API and run the dashboard separately:

~~~bash
cd frontend
npm install
npm run dev
~~~

Open http://localhost:5173. The local demo uses the development-only key `local-demo-key`, prefilled by the dashboard. Change it before any shared environment. Demo data is stored in `data/bm25_corpus.json`.

## Docker Compose

~~~bash
cp .env.example .env
docker compose up --build
~~~

Open http://localhost:8080. The API is available at http://localhost:8000. The named volume persists the BM25 corpus. Docker demo mode does not require any provider secrets.

## Switch on the real provider pipeline later

Add the credentials to your private environment (never commit them):

- `GOOGLE_API_KEY` — Gemini chat generation and embeddings.
- `PINECONE_API_KEY` — serverless vector index.
- `COHERE_API_KEY` — Cohere Rerank.

Then set `RAG_MODE=live` (or `auto` to use live only when all three keys are present). The live pipeline uses LangChain chunking, Gemini embeddings, Pinecone vector search, BM25, reciprocal-rank fusion, Cohere reranking, structured Gemini answer segments, citation validation, and a separate evidence-support check.

Create a Pinecone cosine index with dimension 3072, or set `PINECONE_CREATE_INDEX=true` to allow the API to create it. Do not change embedding models or dimensions after indexing without re-embedding the corpus.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health and active mode |
| GET | `/auth/check` | Verify API key |
| POST | `/documents` | Upload and index a document |
| GET | `/documents` | List indexed documents |
| DELETE | `/documents/{source_id}` | Delete a document |
| POST | `/query` | Hybrid search and cited answer |

All document and query endpoints require `X-API-Key`. The demo default is for local development only. Production rejects the default key.

## Architecture

- Frontend: React, Vite, Lucide, responsive dark SaaS dashboard.
- API: FastAPI, Pydantic, SlowAPI, secure headers, host and CORS allowlists.
- Ingestion: PDF/DOCX/Markdown/TXT extraction and LangChain recursive chunking.
- Demo: local TF-IDF + BM25 + RRF + deterministic extractive citations.
- Live: Gemini embeddings and generation + Pinecone + BM25 + RRF + Cohere Rerank.
- Evidence: citation IDs are checked against retrieved sources; live claims receive a separate model support check.

## Security and production boundaries

This project is a single-workspace prototype, not a multi-tenant production document platform. Do not upload confidential material until proper identity, tenant/document ACL enforcement, private object storage, malware scanning, shared rate limits, audit logs, backup/restore, and adversarial RAG security tests are implemented. The LLM verifier is a safeguard, not proof of factual correctness.

For production set `ENVIRONMENT=production`, a unique high-entropy `API_KEY`, exact `ALLOWED_HOSTS`, exact `CORS_ORIGINS`, HTTPS, and `RAG_MODE=live`. Keep secrets in the hosting provider's secret manager. Never place provider keys in frontend variables.

## Tests

~~~bash
pip install -r requirements-dev.txt
pytest -q
~~~

GitHub Actions tests the backend and builds the production frontend on pushes and pull requests.

MIT License.
