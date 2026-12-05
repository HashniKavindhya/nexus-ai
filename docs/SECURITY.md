# Local security and privacy

## Trust boundary

Run NexusAI on your own computer. Compose binds the frontend and API to `127.0.0.1`; PostgreSQL and Redis stay on the Compose network in the normal configuration. FastAPI accepts only `localhost` and `127.0.0.1` Host headers. Keep Vite and Uvicorn on loopback. Use the same host in the browser throughout a demo.

The frontend uses an HTTP-only session cookie with SameSite=Lax. PostgreSQL stores password hashes and session token digests. Server-side expiry and logout revoke access. Protected write requests require the session-bound CSRF header. Source-address authentication attempts are limited in Redis. Sign-in and registration require reachable Redis.

Every protected data route uses the authenticated account as its ownership boundary. Foreign object IDs are denied, including document page and report paths. Search applies the owner filter before vector ranking. Cache keys are also scoped by account and corpus revision. Research progress excludes prompts, document content and draft responses until the final authorized result.

## Data handling

- PDF originals, extracted pages, cached answers and transcripts can contain sensitive content. Use synthetic material in a portfolio demo. Existing local storage and backups should be handled as private data.
- Indexing computes embeddings locally. Generation sends applicable excerpts and prompt context to the Gemini models you configure. Live generation is optional for verification and uses your provider account. Automated tests stub Gemini and embedding generation.
- The research workflow disables external LangGraph tracing even if tracing is enabled in the shell. Generated Markdown suppresses automatic image loading. Ordinary links remain clickable and use a no-referrer link policy.
- Keep `backend/.env`, database dumps, uploads, session cookies and cache contents out of release assets. SQL examples in [TESTING.md](TESTING.md) use counts, validity flags, and identifiers instead of raw credentials or token digests.

## Deliberate local limitations

Local HTTP needs `SESSION_COOKIE_SECURE=false`. There is no public ingress, account recovery or audit-log service. Shared proxy addresses can share an authentication rate-limit bucket. Expired session rows remain in the local database after expiry; they cannot authenticate. Circuit and active cancellation state are per process. In-flight requests use the session authorized when they started. A retry can resume a saved response and does not guarantee that an uncommitted provider call ran exactly once. Citation verification is evidence checking, so review the quoted passages when accuracy matters.

The release checklist covers local verification in [TESTING.md](TESTING.md) and [RELEASE.md](RELEASE.md).
