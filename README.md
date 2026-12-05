# NexusAI — Multi-Agent Research Intelligence Platform

NexusAI is a full-stack AI-powered research assistant designed to transform PDF documents into searchable knowledge and generate evidence-grounded research findings.

The platform combines Retrieval-Augmented Generation (RAG), semantic vector search, multi-agent orchestration, persistent conversation memory and automated research reporting.

## Features

- PDF document upload, extraction and indexing
- Semantic search using Sentence Transformers
- PostgreSQL vector storage with pgvector and HNSW indexing
- Document-grounded question answering using Gemini
- Multi-agent research workflows using LangGraph
- Query decomposition and round-robin evidence retrieval
- Automated citation validation and repair
- LLM-based evidence verification and bounded answer revision
- Automatic language model fallback
- Redis response caching
- Persistent conversation history
- Downloadable PDF research reports
- Research analytics dashboard
- Responsive React and TypeScript interface

## Application Screenshots

### Research Workspace
![Research Workspace](assets/workspace.png)

### Document Management
![Document Library](assets/documents.png)

### Multi-Agent Research
![Agent Execution](assets/agents.png)

### Evidence and Citations
![Supporting Citations](assets/citations.png)

### Research Analytics
![Analytics Dashboard](assets/analytics.png)

### PDF Research Report
![PDF Report](assets/report.png)

### API Documentation
![Swagger UI](assets/swagger.png)

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Tailwind CSS, Vite |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Vector Search | pgvector, HNSW |
| Embeddings | Hugging Face Sentence Transformers |
| Generative AI | Google Gemini API |
| Agent Orchestration | LangGraph |
| Caching | Redis |
| PDF Processing | PyMuPDF, ReportLab |
| Infrastructure | Docker, Docker Compose, Nginx |
| Testing and CI | Pytest, GitHub Actions |

## Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[FastAPI Backend]
    B --> C[Quick Chat RAG]
    B --> D[LangGraph Research Workflow]
    C --> E[Semantic Retrieval]
    D --> E
    E --> F[PostgreSQL and pgvector]
    C --> G[Gemini API]
    D --> G
    B --> H[Redis Cache]
    B --> I[Conversation Memory]
    B --> J[PDF Reports and Analytics]
```

## Research Agents

| Agent | Responsibility |
|---|---|
| Planner | Research task decomposition |
| Retriever | Evidence collection |
| Researcher | Grounded answer generation |
| Analyst | Comparative analysis |
| Verifier | Citation and evidence review |
| Reporter | Final response preparation |
| Supervisor | Conditional routing and revision control |

## Project Structure

```text
nexus-ai/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── prompts/
│   │   ├── routers/
│   │   └── services/
│   ├── alembic/
│   ├── tests/
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── nginx.conf
│   └── Dockerfile
├── docker/
│   └── init.sql
├── docs/
├── assets/
├── .github/workflows/
├── docker-compose.yml
└── README.md
```

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Google Gemini API key
- Internet connection for initial dependency and model downloads

### Environment Configuration

Copy `backend/.env.example` to `backend/.env`.

Configure the database password and Gemini API key. Select a Gemini model available under your API project's quota.
Set `LLM_FALLBACK_MODELS` to a comma-separated list of other models available to your project if you want fallback.

Never commit the actual `.env` file.

### Run with Docker

The first command validates Compose interpolation without printing the resolved configuration.

```bash
docker compose --env-file backend/.env config --quiet
docker compose --env-file backend/.env up --build -d
```

Open:

- Frontend: http://localhost:5173
- Backend documentation: http://localhost:8082/docs

### Local Development

Configure PostgreSQL with pgvector and start Redis.

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
python -m uvicorn app.main:app --reload --port 8082
```

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

### Running Tests

```bash
cd backend
python -m pytest tests -v
```

```bash
cd frontend
npm run lint
npm run build
```


### Accounts and session settings

Open the frontend and create an account at `/register`, then sign in. NexusAI stores an Argon2id password hash and a SHA-256 digest of each random session token. The browser sends the HTTP-only session cookie automatically. The frontend keeps a session-specific CSRF token in memory and adds it to state-changing requests.

| Setting | Local development | HTTPS configuration |
| --- | --- | --- |
| `SESSION_COOKIE_SECURE` | `false` for loopback HTTP | `true` for a Secure, host-only `__Host-` cookie |
| `SESSION_TTL_SECONDS` | `28800` (eight hours) | Choose an explicit expiration |
| `REDIS_URL` | Reachable Redis instance | Private Redis reachable by the API |

The frontend and API use the same origin through Vite or Nginx. Keep that arrangement for cookie and CSRF protection. Registration and login each allow ten attempts per source address per minute. Redis must be reachable for those two operations. With the local Docker proxy, browsers may share the proxy's address and rate-limit bucket. Production deployment is outside this milestone.

### Upgrade a Version 1 database

Back up PostgreSQL and the uploads volume first. Apply migrations only to the database you intend to upgrade. The Compose backend applies Alembic migrations on startup. When running the backend directly, run `python -m alembic upgrade head` from `backend` before starting Uvicorn.

Legacy records start with a null owner and stay invisible to all accounts. Register the destination account, then preview and explicitly apply the assignment. This command assigns **all** unowned documents and conversations to the specified account. Pages, chunks, messages, and reports follow their parent records. Run it only when the same account should receive all legacy records. If different owners should receive different records, leave them hidden pending a record-level assignment.

```powershell
docker compose --env-file backend/.env exec backend python -m app.backfill_ownership --email "<account-email>"
docker compose --env-file backend/.env exec backend python -m app.backfill_ownership --email "<account-email>" --apply
```

For a locally run backend, use the same `python -m app.backfill_ownership` commands from `backend` without the Compose prefix. A failed backfill rolls back as one transaction. If the destination already uploaded a PDF matching a legacy record, resolve that collision before retrying. A downgrade restores the V1 schema and removes V2 account and session information. PostgreSQL rejects the downgrade atomically if restoring global PDF hash uniqueness would fail.

### Authentication API

| Method and path | Required | Outcome |
| --- | --- | --- |
| `POST /api/auth/register` | JSON `email`, `password` (12?128 characters), and `X-CSRF-Token: 1` | `201` with user profile |
| `POST /api/auth/login` | JSON credentials and `X-CSRF-Token: 1` | Session cookie and JSON `user` and `csrf_token` |
| `GET /api/auth/me` | Session cookie | Restored user profile and CSRF token |
| `POST /api/auth/logout` | Session cookie and session-specific `X-CSRF-Token` | `204`, revokes the stored session and clears the cookie |

Send the session cookie on all research API requests, and send the returned CSRF token in `X-CSRF-Token` on their POST and DELETE requests. An absent or expired session returns `401`. An invalid CSRF token returns `403`. IDs outside the signed-in user's ownership return `404`. The root and basic health check are public. Swagger, ReDoc, and OpenAPI are enabled for local HTTP and disabled when secure cookies are enabled.

The V2 materialized SQL query selects the user's indexed chunks before ranking by cosine distance. It preserves the existing HNSW index but uses exact ranking for scoped queries. Review that tradeoff against realistic corpus sizes before public deployment.

### Repairing the shared Windows Python environment

The existing launcher requires its original Python 3.12 installation. Use `py -0p` and inspect the environment's `pyvenv.cfg` to locate it. If the base is missing, reinstall a compatible 64-bit Python 3.12 and back up the virtual environment configuration before using `py -3.12 -m venv --upgrade "<path-to-shared-.venv>"`. This updates the launcher in place. Avoid `--clear` and verify the repaired environment with `python -m pip check` before reinstalling any packages.

### Integration tests

The default pytest run includes unit and SQLite authentication tests. CI also runs the two-account integration test against a disposable database named `nexus_test` with pgvector and a private Redis instance. Embeddings and Gemini outputs are mocked. For a disposable database with the vector extension and migrations already applied, set the usual `DB_*` and `REDIS_URL` variables and run from `backend`.

```powershell
$env:NEXUS_RUN_INTEGRATION = '1'
python -m pytest tests/test_postgres_isolation.py -v
Remove-Item Env:NEXUS_RUN_INTEGRATION
```

Set `NEXUS_INTEGRATION_MOCK_REDIS=1` only when validating the PostgreSQL portions locally without Redis. This mode does not exercise the Redis server or its rate-limit script.

## Live research and reliability

Deep Research in the workspace uses an authenticated POST stream. Quick Chat and the original synchronous endpoints remain available. Run the migration before starting the new backend. Compose applies it on backend startup.

### Streaming API

| Operation | Request | Behavior |
| --- | --- | --- |
| Open or reconnect | `POST /api/conversations/{id}/research/stream` | JSON `question`, `request_id` (UUID), optional `document_id`, and `top_k`. Use the same UUID and inputs when reconnecting. |
| Cancel | `DELETE /api/conversations/{id}/research/stream/{request_id}` | Signals the active worker for this account. The browser can also abort the HTTP connection. |
| Existing transcript | `GET /api/conversations/{id}/messages` | Returns the saved exchange if it committed before a disconnect. |

Both streaming mutations require the session cookie and `X-CSRF-Token`. The stream emits JSON SSE data frames with a UTC `timestamp` and `type`. Lifecycle events are `research_started`, `stage_started`, `stage_completed`, `revision_requested`, `cache_hit`, `final`, `cancelled`, and `error`. Only `final` includes the saved answer, citations, and verification outcome. An `error` frame carries a safe `message` and numeric `status` after HTTP headers have been sent. Comment frames keep the connection open during slow stages. Nginx buffering is disabled so progress reaches the browser as it happens.

### Execution architecture

1. FastAPI checks the session, CSRF token, conversation ownership, and any selected document. The stream worker uses its own SQLAlchemy session and repeats the relevant ownership checks.
2. LangGraph emits fixed-label events around actual planning, evidence retrieval, drafting, verification, revision, and reporting. The browser renders the timeline and calculates elapsed time locally.
3. A transaction-scoped advisory lock prevents concurrent execution of the same conversation/request pair across workers. The user and assistant messages commit together, and PostgreSQL enforces uniqueness on the saved request ID. Reconnecting after a commit returns that saved message. Reconnecting before a commit can restart the workflow. Cancellation and disconnects stop work cooperatively, so a Gemini call already in flight can finish and a cancellation racing with commit can still leave one saved exchange.
4. A request-scoped execution object follows each agent across threads. It records the configured model, actual Gemini response version when provided, per-stage attempts and outcomes, successful calls, fallbacks, citation repairs, revisions, and duration. On a cache hit or replay, the original generation metadata remains available and the current request reports zero provider attempts.
5. Cache keys read one corpus revision from the account row. Indexing, deletion, and legacy ownership assignment update that revision in the same transaction as the underlying change. Revisions are conservative across the account, so changing any indexed document invalidates that account?s cached evidence.

A **retry** repeats a transient failure on the same model. **Fallback** moves to another configured Gemini model. A **circuit breaker** temporarily stops sending traffic to a failing model and allows one probe after cooldown. Quota errors open a circuit immediately. Permanent provider errors return without retry or fallback. Model circuits and explicit cancellation signals are process-local. PostgreSQL idempotency still applies across workers. Keep fallback models eligible under your existing quota.

| Environment variable | Default | Behavior |
| --- | --- | --- |
| `LLM_TIMEOUT_SECONDS` | 12 | Caps each SDK request, also bounded by remaining workflow time |
| `LLM_RETRIES` | 1 | Same-model retry cap, configurable from 0 to 2 |
| `LLM_MAX_ATTEMPTS` | 8 | Total SDK attempts across stages and models |
| `LLM_BREAKER_THRESHOLD` | 2 | Consecutive transient failures that open a per-model circuit |
| `LLM_COOLDOWN_SECONDS` | 30 | Time before the next half-open probe |
| `WORKFLOW_TIMEOUT_SECONDS` | 75 | Deadline for research and Quick Chat execution checks |
| `MAX_RESEARCH_STREAMS` | 4 | Concurrent streaming workers per process |

`GET /api/live` checks FastAPI only. `GET /api/ready` returns `503` if PostgreSQL, the required schema, or Redis is unavailable. `GET /api/health` exposes the same dependency state for the Settings page and returns `200` for a responding API. Gemini status is observational and never sends a probe request. Analytics aggregate only the signed-in account's saved, non-cached generation attempts. In-flight and failed workflow metrics are available in logs, while historical messages without telemetry are excluded from generation latency and model summaries.

### Retrieval evaluation

Run against a disposable PostgreSQL database with pgvector and HNSW available. The runner creates temporary tables in one transaction and uses synthetic vectors, relevance labels, and a second owner with intentionally closer distractors.

```powershell
Set-Location backend
python -m app.retrieval_eval --k 4 --runs 5
```

Recall measures how many relevant chunks were retrieved. Precision measures how many of the K slots were relevant. Mean reciprocal rank measures how early the first relevant chunk appeared. SQL timings include the database round trip and exclude the embedding model. The benchmark compares the application's exact owner-first query shape with a partial HNSW index scoped to one synthetic owner. It reports whether the index was used. The experiment does not establish latency or relevance on production corpora. The application continues to use exact owner-first ranking.

## Engineering Highlights

- Modular service-oriented backend architecture
- Structured LLM responses with Pydantic
- Conditional agent routing and bounded reflection loops
- Deterministic citation validation
- Automatic model fallback for temporary provider failures
- Document-aware cache invalidation
- Graceful degradation when Redis is unavailable
- Persistent relational and JSONB conversation storage

## Limitations

NexusAI Version 2 supports authenticated accounts and is intended for local use.

AI-generated findings and automated verification may contain errors. Original documents should always be reviewed before relying on research conclusions.

Gemini API availability and usage depend on provider quotas. Docker integration and automated workflows should be verified in the target environment.

Live agent streaming and public production deployment are planned future improvements.

## Future Improvements

- Local open-weight language model integration
- Live agent execution streaming
- Retrieval quality benchmarking
- Automated factual-grounding evaluation
- Production deployment

## Author

**Hashni Kavindhya**

Computer Science undergraduate | AI Engineering | Full-Stack Development

GitHub: https://github.com/HashniKavindhya
