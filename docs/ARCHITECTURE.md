# NexusAI V2 architecture

NexusAI is a local, single-machine portfolio application. React and TanStack Query handle the workspace. Vite proxies API requests during development and Nginx proxies them in Compose. FastAPI serves the API. PostgreSQL stores users, sessions, PDF metadata, pages, vectors and transcripts. Redis handles login and registration rate limits and caches grounded responses.

```mermaid
flowchart LR
    A[React workspace] --> B[Vite or Nginx]
    B --> C[FastAPI]
    C --> D[(PostgreSQL and pgvector)]
    C --> E[(Redis)]
    C --> F[Local PDF extraction and embeddings]
    C --> G[LangGraph research workflow]
    G --> D
    G --> H[Configured Gemini models]
    G -->|Safe stage events| A
```

## Request flows

1. **Login.** Redis bounds attempts per source address. FastAPI verifies an Argon2id password hash, stores a digest of a random session token in PostgreSQL, and returns the token in an HTTP-only cookie. React keeps the CSRF value from the session response in memory.
2. **Upload and index.** The API checks ownership, validates and parses the PDF, then stores the original file and extracted pages. Indexing builds page chunks and local Sentence Transformer embeddings. The indexing transaction replaces chunks and increments the owner's corpus revision together.
3. **Quick Chat.** Conversation history helps resolve references. PostgreSQL selects only the account's indexed chunks before cosine ranking. Gemini receives selected snippets and the question. Citation validation checks referenced identifiers and attempts one repair when needed. The exchange is committed as a user message and an assistant response.
4. **Deep Research.** LangGraph plans, retrieves, drafts, verifies, optionally revises, and reports. SSE events describe stage progress, without prompts or drafts. The stream uses its own database session. A per-request advisory lock and a unique message constraint protect the transcript from duplicate retries. A final event is emitted after the exchange commits.
5. **Reports and analytics.** Reports resolve the transcript through the owning conversation. Analytics aggregate that account's saved messages. An invalid or foreign ID is treated as unavailable to the current account.

Users own documents and conversations. Pages and chunks inherit ownership through documents. Messages and PDF reports inherit it through conversations. Existing V1 rows with no owner remain hidden until assigned through the explicit procedure in [TESTING.md](TESTING.md#11-legacy-ownership-preview).

## Reliability decisions

- Request and workflow budgets bound Gemini calls. A per-model circuit temporarily diverts traffic away from transiently failing providers. Only configured Gemini models are candidates.
- Streaming cancellation is cooperative. A completed provider call can finish after the client leaves. A reconnect with the same UUID can replay a committed result, or restart work when no result committed.
- Response cache keys include the owner, conversation, question, retrieval parameters and corpus revision. The revision prevents reuse of evidence after the index changes. A Redis cache failure falls back to generation, while authentication rate limiting fails closed.
- The application ranks exact owner-scoped results for predictable relevance. The HNSW index remains in the schema, and the evaluation runner compares an owner-partial index on a synthetic corpus. See [BENCHMARKS.md](BENCHMARKS.md).

The [environment example](../backend/.env.example) documents local session and execution settings. Defaults are an eight-hour session, a 12-second Gemini request timeout, one same-model retry, eight provider attempts per workflow, a 30-second cooldown after quota or repeated transient failures, a 75-second workflow limit, and up to four concurrent research streams per process. Cooldown and retry limits can be tuned without changing providers.

See [API.md](API.md) for endpoint contracts, [SECURITY.md](SECURITY.md) for the local trust boundary, and [TESTING.md](TESTING.md) for reproducible checks.
