# NexusAI — Multi-Agent Research Intelligence Platform

NexusAI V2 is a local portfolio application that turns PDFs into searchable evidence for document-grounded research.

The platform combines Retrieval-Augmented Generation (RAG), semantic vector search, multi-agent orchestration, persistent conversation memory and automated research reporting.

## Features

- Account-scoped documents, conversations, search and reports
- Live Deep Research timeline with cancellation and retry-safe persistence
- PDF document upload, extraction and indexing
- Semantic search using Sentence Transformers
- Account-scoped exact vector retrieval with pgvector and a reproducible HNSW comparison
- Document-grounded question answering using Gemini
- Multi-agent research workflows using LangGraph
- Query decomposition and round-robin evidence retrieval
- Automated citation validation and repair
- LLM-based evidence verification and bounded answer revision
- Configurable Gemini fallback and model-level circuit breakers
- Redis response caching
- Persistent conversation history
- Downloadable PDF research reports
- Research analytics dashboard
- Responsive React and TypeScript interface

## Application Screenshots

### Sign In and Registration
![Sign In](assets/login.png)
![Registration](assets/register.png)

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

## Run locally

Prerequisites include Docker Desktop with Compose and a local `backend/.env` based on [the environment example](backend/.env.example). Keep the stack on loopback. Use the correct database password if you already have a Compose volume, and back up any existing database and uploads before applying a migration.

```powershell
docker compose --env-file backend/.env config --quiet
docker compose --env-file backend/.env up --build -d
```

Open `http://localhost:5173/register` to create a local account. Use `http://localhost:8082/docs` for developer API documentation. The backend applies Alembic on startup. If you want to work outside Docker, use a Python 3.12 environment and PostgreSQL with pgvector and Redis on loopback. From `backend`, run `python -m alembic upgrade head` and `python -m uvicorn app.main:app --host 127.0.0.1 --port 8082`. From `frontend`, run `npm.cmd ci` then `npm.cmd run dev` in a separate terminal.

For a recruiter demo, create two accounts, upload and index a synthetic PDF in one, and show that the other account cannot see it. Show Quick Chat evidence, the Deep Research timeline, a downloaded PDF report and scoped analytics. Live generation uses your configured Gemini account and sends relevant excerpts for processing. The automated tests use mocked Gemini and require no provider key.

## Verification and documentation

| Guide | Contents |
| --- | --- |
| [Testing and demo](docs/TESTING.md) | Windows setup, actual commands, browser walkthrough, SQL checks and troubleshooting |
| [Architecture](docs/ARCHITECTURE.md) | Services, data ownership, request flows and reliability |
| [API](docs/API.md) | Authentication, main endpoints and SSE contract |
| [Security](docs/SECURITY.md) | Local trust boundary, privacy and known limitations |
| [Benchmarks](docs/BENCHMARKS.md) | Reproducible retrieval results and their limitations |
| [Release](docs/RELEASE.md) | Final review checklist and draft GitHub release notes |

NexusAI V2 is a local portfolio application. Its generated findings can be incomplete or inaccurate, and citations should be checked against the source PDF. No hosted demo or cloud account is required.

## Author

**Hashni Kavindhya**

Computer Science undergraduate focused on AI engineering and full-stack development.

[GitHub](https://github.com/HashniKavindhya)
