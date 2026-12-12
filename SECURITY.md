# Security Guide and Production Readiness

## Current security controls in this starter

- Shared API-key authentication on document and query routes.
- Constant-time API-key comparison.
- API key stored in browser session storage; disconnect clears it.
- Exact-origin CORS allowlist and trusted-host allowlist.
- Production mode disables interactive OpenAPI documentation.
- Security response headers: no-sniff, frame denial, no-referrer, restrictive permissions, no-store.
- Per-route in-process rate limits.
- Request Content-Length limit and application upload-size limit.
- Upload extension and basic file-signature checks for PDF/DOCX; UTF-8 and NUL checks for text.
- Pydantic request models reject unknown fields.
- Errors returned to clients do not include provider exception messages.
- Retrieved passages are explicitly treated as untrusted data in generation and verification prompts.
- BM25 data uses JSON, not pickle.

## Important scope boundary

The current application is a SINGLE TRUSTED WORKSPACE PROTOTYPE. It uses one shared API key and one shared Pinecone/BM25 corpus. It does not implement accounts, per-user authorization, tenant isolation, per-document ACLs, or organization boundaries. Anyone holding the shared key can access all indexed documents and delete them. Do not expose this configuration to untrusted users.

## Required before production or multi-user use

### Identity and authorization
- Replace the shared API key with a real identity provider and short-lived, validated sessions or JWTs.
- Enforce authorization in deterministic backend code on every document, query, and deletion operation.
- Add tenant and owner IDs to every document/chunk; filter both Pinecone and BM25 retrieval by authorized tenant/document IDs.
- Use tenant-scoped Pinecone namespaces or an equivalent isolation design; never trust tenant IDs supplied by the browser without server-side authorization.
- Add role-based access, revocation, audit events, and session expiry.

### Upload and document handling
- Enforce request-body limits at the reverse proxy before multipart parsing; the app-level check alone cannot prevent parser resource exhaustion.
- Add malware scanning, archive-bomb protections, parser timeouts, and stricter PDF/DOCX resource limits.
- Validate actual file structure, not only filename extensions or MIME headers.
- Store originals in private object storage with encryption, retention policy, and access checks; never serve uploads from a public static directory.
- Add OCR only through a sandboxed, resource-limited worker if scanned PDFs are required.

### RAG and LLM risks
- Treat every retrieved passage as untrusted content. Prompt instructions are not an authorization boundary.
- Apply document ACL filters before retrieval, not after generation.
- Test direct and indirect prompt injection, poisoned documents, citation spoofing, cross-tenant retrieval, sensitive-data extraction, and oversized context attacks.
- Do not give the model tools or privileges it does not need.
- Keep secrets, access tokens, internal prompts, and authorization decisions out of model context.
- Evaluate citation attribution with a curated benchmark and adversarial cases. LLM-based verification can be wrong; it is not a proof of factuality.

### API and infrastructure
- Terminate HTTPS at a trusted edge and configure exact ALLOWED_HOSTS and CORS_ORIGINS.
- Put shared rate limiting, quotas, request-size enforcement, and abuse detection at the gateway. Current in-process rate limits reset on restart and are not shared across replicas.
- Add structured audit logging without logging API keys, document contents, prompts, or personal data.
- Add monitoring for provider failures, unusual retrieval volumes, deletion events, and cost spikes.
- Use a secret manager, rotate keys, and restrict provider key permissions.
- Pin and regularly scan dependencies; review transitive dependency advisories.
- Back up and restore Pinecone vectors and the BM25 corpus as one consistent dataset.
- Define deletion propagation and retention guarantees for third-party model providers.

## Deployment checklist

- [ ] ENVIRONMENT=production
- [ ] Strong random API_KEY or replace prototype auth with identity provider
- [ ] ALLOWED_HOSTS contains only the backend hostname(s)
- [ ] CORS_ORIGINS contains only the exact frontend origin(s)
- [ ] HTTPS enabled at the edge
- [ ] Edge body-size limit set (at or below the application limit)
- [ ] Shared rate limiter and quotas configured for multi-instance deployment
- [ ] Secrets stored outside Git and rotated
- [ ] Tenant/document authorization implemented before multi-user access
- [ ] Malware scanning and parser resource limits enabled
- [ ] Provider data-processing and retention terms reviewed
- [ ] Security tests and RAG prompt-injection evaluation pass
- [ ] Backups and deletion workflows tested
