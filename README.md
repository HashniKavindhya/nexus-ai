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

Never commit the actual `.env` file.

### Run with Docker

```bash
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

NexusAI Version 1.0 is a single-user local research prototype.

AI-generated findings and automated verification may contain errors. Original documents should always be reviewed before relying on research conclusions.

Gemini API availability and usage depend on provider quotas. Docker integration and automated workflows should be verified in the target environment.

Authentication, multi-user isolation, live agent streaming and public production deployment are planned future improvements.

## Future Improvements

- User authentication and authorization
- Multi-user document isolation
- Local open-weight language model integration
- Live agent execution streaming
- Retrieval quality benchmarking
- Automated factual-grounding evaluation
- Production deployment

## Author

**Hashni Kavindhya**

Computer Science undergraduate | AI Engineering | Full-Stack Development

GitHub: https://github.com/HashniKavindhya