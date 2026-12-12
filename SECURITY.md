# Security Guide

## Implemented baseline
- API key required for protected document/query routes; constant-time comparison.
- Production refuses the local demo API key.
- Exact-origin CORS and trusted-host allowlists.
- Security response headers and disabled interactive API docs in production.
- Request and upload size limits, file type/signature checks, strict Pydantic schemas.
- In-process API rate limits and sanitized API errors.
- BM25 corpus persisted as JSON rather than pickle.
- Local demo uses extractive source sentences; live answers require valid source IDs and a separate evidence-support check.

## Scope limitation
This is a single trusted workspace. It does not provide user accounts, tenant isolation, per-document ACLs, or organization-level authorization. Anyone with the workspace API key can read and delete all indexed documents. Do not expose it to untrusted users or process confidential documents in production.

## Required before multi-user production
1. Add a real identity provider and short-lived sessions.
2. Enforce tenant and document ACLs before both BM25 and vector retrieval.
3. Use tenant-scoped Pinecone namespaces and server-side ownership checks.
4. Add private encrypted object storage for originals and a deletion/retention workflow.
5. Add malware scanning, parser sandboxing, archive-bomb controls, and OCR isolation.
6. Move rate limits and quotas to a shared gateway; in-process limits are per worker.
7. Add structured audit events without recording secrets, prompts, or document bodies.
8. Test direct/indirect prompt injection, poisoned docs, citation spoofing, data leakage, and cross-tenant retrieval.
9. Review Google, Pinecone, and Cohere data retention and processing terms.
10. Add dependency scanning, key rotation, backups, restore drills, and alerting.

## Deployment checklist
- [ ] ENVIRONMENT=production
- [ ] RAG_MODE=live
- [ ] Unique high-entropy API_KEY
- [ ] GOOGLE_API_KEY, PINECONE_API_KEY, COHERE_API_KEY set in secret manager
- [ ] ALLOWED_HOSTS and CORS_ORIGINS exact
- [ ] HTTPS and edge request-size limits
- [ ] Shared rate limits and quotas
- [ ] Identity, tenant isolation, and document ACLs before multi-user access
- [ ] Malware scanning and private storage
- [ ] Prompt-injection and data-exfiltration tests
- [ ] Backups, restore and deletion propagation tested
