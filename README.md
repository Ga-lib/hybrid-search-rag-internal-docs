# Hybrid Search RAG over Internal Docs

Citation-first RAG API combining dense vector retrieval, BM25 keyword search, Reciprocal Rank Fusion (RRF), Cohere reranking, and claim-level evidence verification.

## Pipeline
1. Upload PDF, DOCX, Markdown, or TXT documents.
2. Split and embed chunks with Google Gemini Embedding.
3. Store vectors and source metadata in Pinecone.
4. Build a BM25 index over the same chunks, persisted as JSON.
5. Run dense and sparse retrieval; fuse with RRF.
6. Rerank candidates with Cohere.
7. Generate cited answer segments with Gemini.
8. Verify each segment against its cited evidence; omit unsupported segments.

## Stack
Python 3.11+, FastAPI, LangChain, Gemini API, Pinecone, rank_bm25, Cohere Rerank.

## Setup
1. Get API keys from Google AI Studio, Pinecone, and Cohere.
2. Copy .env.example to .env and fill in keys.
3. Create a Pinecone serverless index with dimension 3072 and cosine metric, or enable PINECONE_CREATE_INDEX.
4. Install and run:

~~~bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
~~~

Open http://localhost:8000/docs.

## API
- GET /health
- POST /documents (multipart field: file)
- GET /documents
- DELETE /documents/{source_id}
- POST /query (JSON: {"question":"What is our retention policy?","top_k":5})

Protected routes require X-API-Key. Configure secrets using .env; never commit credentials or internal documents.

## Important
This starter uses a single-tenant corpus and shared API key. Add user identity, tenant-scoped namespaces, authorization, audit logs, rate limits, and secret management before multi-user deployment. Review provider data terms before uploading confidential or regulated documents. Cohere trial access is for prototyping; check plan terms before commercial use. Scanned PDFs require OCR.

Citation checks are safeguards, not mathematical proof. Evaluate with representative question-answer datasets before high-stakes use. Pinecone vectors and the local BM25 JSON corpus must be kept consistent and backed up together.

## Tests
~~~bash
pip install -r requirements-dev.txt
pytest -q
~~~

MIT License.
