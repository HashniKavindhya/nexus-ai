# Version 2 local release checklist

1. Run the checks in [TESTING.md](TESTING.md) and record the exact environment, test results and any manual checks still outstanding.
2. Use a synthetic PDF for the demonstration. Show registration, account separation, indexing, research evidence, the live timeline, PDF export, analytics and Settings. The full model-backed demo requires a locally configured Gemini key and available quota. Use the mocked test flow if Gemini is unavailable.
3. Review `git status --short` and `git diff --check`. Confirm the candidate excludes private environment files, uploads, database dumps, caches, build output and real account data. Review screenshots before using them in a release.
4. After approval, commit the reviewed changes, let GitHub Actions run and confirm the results. Review the release draft before creating a tag or publishing a GitHub release. Keep the release local-use only.

## Verification baseline

The Windows release check on 2026-12-05 ran **46 backend tests** against Docker PostgreSQL 17.12, pgvector 0.8.7 and Redis 7.4.12. Gemini and embeddings were mocked. Real MiniLM embeddings also indexed and retrieved the synthetic PDF in offline mode using existing model weights. Headless Chrome passed the release flow on both the native API with Vite preview and the isolated Docker stack through Nginx. It checked authorization, persistence, a live progress frame before completion, cancellation and PDF download with synthetic models. Docker startup, readiness, graceful shutdown, login and logout also passed with the current backend code on a cached dependency image. Frontend lint and build, npm audit, Compose validation and actionlint passed.

The project owner confirmed that all manual application tests passed. This sign-off covers the manual application walkthrough in [TESTING.md](TESTING.md#8-browser-demonstration). The automated results above were recorded separately.

A clean backend image build hit package-registry read timeouts and DNS retries. The clean rebuild was stopped after the cached-image runtime passed. Use the Compose build retry or native startup in [TESTING.md](TESTING.md). The manual sign-off did not specify whether live Gemini was used. GitHub-hosted CI remains unverified.

## Draft release notes

**NexusAI V2 Local Research Workspace**

- Account-scoped PDF libraries, conversations, reports, vector retrieval and response caching.
- Document-grounded Quick Chat and LangGraph Deep Research with live execution stages, cancellation and retry-safe transcript persistence.
- Gemini fallback and circuit cooldowns with per-stage model telemetry.
- Local Compose stack, private configuration, reproducible retrieval metrics and a Windows testing walkthrough.

See [security scope](SECURITY.md), [benchmark results](BENCHMARKS.md), and the [demo walkthrough](TESTING.md#8-browser-demonstration).

Suggested commit message `chore: finalize NexusAI V2 local release`.
