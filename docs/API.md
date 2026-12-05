# NexusAI local API

Use the frontend origin for browser calls, normally `http://localhost:5173/api`. Direct API access and development Swagger are normally on `http://127.0.0.1:8082/docs`. Keep one hostname for an authenticated workflow because cookies are host-scoped.

## Authentication and error codes

| Request | Result |
| --- | --- |
| `POST /api/auth/register` | With JSON email and password (12?128 characters) and `X-CSRF-Token: 1`, returns the created profile and HTTP 201. |
| `POST /api/auth/login` | With the same header and credentials, sets the session cookie and returns `user` and `csrf_token`. |
| `GET /api/auth/me` | With a valid cookie, returns the current profile and CSRF token. |
| `POST /api/auth/logout` | With the cookie and current CSRF header, revokes the session and returns 204. |

Send the session cookie on protected requests and the session-specific `X-CSRF-Token` header on protected POST and DELETE requests. Typical failure codes are 400 for a disallowed Host or malformed PDF, 401 for missing credentials, 403 for CSRF, 404 for unavailable or other-owner resources, 409 for duplicates or a conflict, 422 for invalid input, 429 for a rate limit, and 503 or 504 for dependency or execution availability limits.

## Research and documents

| Endpoint | Use |
| --- | --- |
| `GET /api/documents`, `POST /api/documents/upload` | List your library or upload multipart `title` and `file`. |
| `GET /api/documents/{id}/pages`, `POST /api/documents/{id}/index` | Read extracted pages or generate the search index. |
| `POST /api/search` | Send `question`, optional `document_id` and `top_k` and receive owner-scoped evidence. |
| `POST /api/chat`, `POST /api/agents/research` | Stateless Quick Chat or Deep Research. |
| `POST /api/conversations`, `GET /api/conversations/{id}/messages` | Create a conversation or read its transcript. |
| `POST /api/conversations/{id}/chat` | Send a synchronous exchange with `mode` of `quick` or `research`. |
| `GET /api/reports/messages/{id}/pdf` | Download a PDF for an owned assistant message. |
| `GET /api/analytics/overview` | Read account-scoped counts and generation statistics. |

### Live Deep Research

`POST /api/conversations/{id}/research/stream` accepts JSON containing `question`, `request_id` (UUID), optional `document_id`, and `top_k`. The response is `text/event-stream`. Read `data:` frames separated by blank lines. Each JSON event has a UTC `timestamp` and a `type`.

- Progress types are `research_started`, `stage_started`, `stage_completed`, `revision_requested`, and `cache_hit`.
- Terminal types are `final`, `cancelled` and `error`. The final frame carries the stored `message` and a `replayed` flag. Errors after the stream starts are signaled with a safe message and status in the frame.
- Reconnect with the same UUID and payload to retrieve a saved response. `DELETE /api/conversations/{id}/research/stream/{request_id}` requests cancellation. The client can also close the stream.
- `answer_model` identifies the model responsible for a usable answer when known. Generation stage telemetry describes the original run. `provider_attempts_this_request` is zero for a cache hit or saved-response replay.

### Health

`GET /api/live` reports that FastAPI is responding. `GET /api/ready` checks PostgreSQL, the expected database schema and Redis and returns 503 when a requirement fails. `GET /api/health` supplies the same diagnostic state for the Settings page. The Gemini field reflects observed availability without sending a provider request.

See [TESTING.md](TESTING.md) for PowerShell examples and database assertions.
