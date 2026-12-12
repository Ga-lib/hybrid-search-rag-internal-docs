# Hybrid Search RAG over Internal Docs

A private-document RAG workspace with a modern React dashboard and a citation-first hybrid retrieval API.

## Product
- Dark, responsive SaaS dashboard with overview, document library, chat, security posture, and settings.
- Upload PDF, DOCX, Markdown, and TXT files; inspect and delete indexed documents.
- Ask natural-language questions and inspect the supporting source passages.
- API-key connection is held in browser session storage and cleared on disconnect.

## Architecture
1. Vite + React dashboard calls the FastAPI service.
2. Document ingestion extracts text and chunks with LangChain.
3. Google Gemini embeddings are stored in Pinecone.
4. BM25 indexes the same chunk corpus.
5. Dense and sparse results are fused with reciprocal rank fusion.
6. Cohere reranks candidates.
7. Gemini drafts cited answer segments; a second pass checks each segment against its cited evidence.
8. Unsupported segments are omitted.

## Stack
Python 3.11+, FastAPI, React, Vite, Lucide, LangChain, Google Gemini API, Pinecone, rank_bm25, Cohere Rerank.

## Run backend
1. Copy .env.example to .env and set a strong API_KEY.
2. Set Google, Pinecone, and Cohere credentials.
3. Create a Pinecone serverless index with dimension 3072 and cosine metric, or enable PINECONE_CREATE_INDEX.
4. Install and run:

~~~bash
pip install -r requirements.txt
uvicorn app.main:app --reload
~~~

API docs are enabled only in development at http://localhost:8000/docs.

## Run dashboard
~~~bash
cd frontend
npm install
# optional: set VITE_API_BASE_URL in frontend/.env.local
npm run dev
~~~

Open http://localhost:5173. The dashboard requests your API key and sends it only to the configured API origin using the X-API-Key header. It stores the key in sessionStorage for the current tab.

## Production configuration
Set ENVIRONMENT=production, a strong random API_KEY, ALLOWED_HOSTS to the backend hostnames, and CORS_ORIGINS to exact frontend origins. Configure HTTPS at the hosting edge. Keep .env out of Git. Configure a request-body limit and rate limiting at the reverse proxy/API gateway as well as the app. The in-process rate limiter is not shared across multiple replicas.

## Security scope and limitations
This starter currently supports one trusted workspace protected by a shared API key. It is **not multi-tenant** and does not provide per-user document ACLs. Do not expose it to untrusted users or upload regulated/confidential documents until the checklist in SECURITY.md is completed. Review provider retention and training terms before sending internal content to third-party model APIs.

Citations and LLM-based evidence checks are safeguards, not formal proof. Test against adversarial and representative documents before relying on outputs for consequential decisions.

## Tests
~~~bash
pip install -r requirements-dev.txt
pytest -q
~~~
GitHub Actions runs backend tests and a production frontend build on pushes to the feature branch and main.

MIT License.
