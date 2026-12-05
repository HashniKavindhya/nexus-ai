# NexusAI V2 testing and demo guide

Use Windows PowerShell or a PowerShell terminal in VS Code. Open **Terminal ? New Terminal** and select **PowerShell** if needed. Start each procedure in the repository unless it says otherwise.

```powershell
Set-Location 'D:\DeveloperPortfolio\02-ai-machine-learning\nexus-ai'
```

Use synthetic PDFs and disposable accounts. Automated tests mock Gemini and embeddings, so they do not use provider quota or download models. The manual model-backed demo is optional and uses your own configured account. Keep the app on loopback. The primary demo host below is `localhost`; cookies are host-scoped, so use it consistently in the browser.

The project owner confirmed that the manual application walkthrough passed for the V2 release candidate. See [the release checklist](RELEASE.md) for the separate automated results and remaining verification limits.

## 1. Shared Python environment

From the repository root, run these checks in PowerShell.

```powershell
$shared = (Resolve-Path '..\semantic-search-learning\.venv').Path
$python = Join-Path $shared 'Scripts\python.exe'
& $python -c "import sys; print(sys.executable); print(sys.base_prefix); print(sys.version)"
& $python -c "import argon2, email_validator, pytest; print('auth and test dependencies available')"
& $python -m pip check
```

Success means the interpreter path ends in `semantic-search-learning\.venv\Scripts\python.exe`, Python reports 3.12, and imports succeed. If the auth imports fail, install just the missing declared dependencies.

```powershell
& $python -m pip install argon2-cffi email-validator
```

If the launcher says **No Python at ...**, check `Get-Content "$shared\pyvenv.cfg"` and `py -0p` in your own Windows session. A sandbox may lack access to the base interpreter even when your own terminal can use it. Keep the launcher when it passes in your normal session. If the base installation is actually missing, restore the same 64-bit Python 3.12 installation when available. If you must point the venv at a different compatible 3.12 install, back up `pyvenv.cfg` in a safe location and use `py -3.12 -m venv --upgrade "$shared"` after closing processes using that environment. Repeat the checks. This procedure does not require deleting the environment or creating a database.

## 2. Compose configuration and local services

Open Docker Desktop and wait for the engine to start. From the repository root, check that `backend/.env` exists with `Test-Path backend/.env`. Copy the example only when the file is missing. Edit it in VS Code and set a local database password consistent with any existing Compose database. Use `SESSION_COOKIE_SECURE=false` for loopback HTTP. Leave `GEMINI_API_KEY` empty if you are only checking the stack and want to avoid generation calls.

```powershell
docker version
docker compose --env-file backend/.env config --quiet
docker compose --env-file backend/.env up --build -d
docker compose --env-file backend/.env ps
docker compose --env-file backend/.env exec postgres pg_isready -U nexus_user -d nexus_ai
docker compose --env-file backend/.env exec redis redis-cli ping
Invoke-RestMethod 'http://localhost:8082/api/live'
Invoke-RestMethod 'http://localhost:8082/api/ready'
```

If this is an existing project, back up PostgreSQL and uploads before starting a new backend that may apply Alembic migrations. Successful config validation is quiet with exit code zero. Expect healthy PostgreSQL, Redis and backend containers, `PONG`, liveness `alive`, and readiness `ready`. The browser should open the login page at `http://localhost:5173`. An unconfigured LLM does not block readiness.

If the backend image build stops at a PyTorch dependency download, retry `docker compose --env-file backend/.env build backend`; the revised Dockerfile caches downloaded wheels. You can use the native backend and Vite commands in the README while Docker downloads are unavailable.

If Compose reports an unhealthy backend, check the readiness endpoint with `curl.exe -i http://localhost:8082/api/ready`. A `404` after upgrading the source usually means `up -d` reused an older backend image. After backing up the database and uploads, run `docker compose --env-file backend/.env up --build -d` to rebuild the images and apply the migrations. A `503` means the endpoint exists and a readiness requirement failed. Use the response fields and backend logs to identify which one.

If Docker reports a named-pipe error or no server section, reopen Docker Desktop and verify WSL is running. If PowerShell cannot find `docker`, reopen the terminal after starting Docker Desktop. For a user-local install, try `& "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\docker.exe" version` to check the executable directly. If a port is busy, run `Get-NetTCPConnection -LocalPort 8082,5173 -State Listen` and identify which app owns it. If the backend is restarting, run `docker compose --env-file backend/.env logs --tail 80 backend`. If PostgreSQL authentication fails after editing an environment file, restore the correct password for the existing database. Retain the volume. Use `docker compose --env-file backend/.env stop` to stop these services while keeping containers and volumes. Then run `docker compose --env-file backend/.env logs --tail 20 backend` and look for `Application shutdown complete` to verify that Uvicorn handled the stop signal.

Open a SQL prompt in the Compose database with the following command. End it with `\q`.

```powershell
docker compose --env-file backend/.env exec postgres psql -U nexus_user -d nexus_ai
```

```sql
SELECT current_database();
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT version_num FROM alembic_version;
SELECT indexname FROM pg_indexes
WHERE schemaname = 'public' AND indexname = 'ix_chunks_embedding_hnsw';
```

Expect the selected database, one pgvector version, Alembic revision `013b3a2143aa`, and one HNSW index. A missing extension on an existing database must be investigated with the database owner. Docker's initialization script only runs for a new data directory.

## 3. Disposable database and Redis for tests

Keep the demo database separate from tests. Open a second PowerShell terminal at the repository root. These commands create independently named containers and publish test ports only on loopback. The example password is a disposable test value.

```powershell
docker run -d --name nexus-v2-test-pg -e POSTGRES_USER=nexus_test -e POSTGRES_PASSWORD=disposable-nexus-test -e POSTGRES_DB=nexus_test -p 127.0.0.1:15433:5432 pgvector/pgvector:pg17
docker run -d --name nexus-v2-test-redis -p 127.0.0.1:16380:6379 redis:7-alpine
docker exec nexus-v2-test-pg pg_isready -U nexus_test -d nexus_test
docker exec nexus-v2-test-pg psql -U nexus_test -d nexus_test -v ON_ERROR_STOP=1 -c 'CREATE EXTENSION IF NOT EXISTS vector'
docker exec nexus-v2-test-redis redis-cli ping
```

If the names already refer to test containers from this guide, run `docker start nexus-v2-test-pg nexus-v2-test-redis` to reuse them. For a missing or unhealthy container, check `docker ps -a` and use `docker logs nexus-v2-test-pg` or `docker logs nexus-v2-test-redis`. If either host port is occupied, choose a different unused port and update the matching environment variable below. At the end, `docker stop nexus-v2-test-pg nexus-v2-test-redis` leaves test data in place.

In the same PowerShell tab, set the test connection and apply migrations. This tab will be used for the backend tests and benchmark.

```powershell
$python = (Resolve-Path '..\semantic-search-learning\.venv\Scripts\python.exe').Path
$env:DB_HOST = '127.0.0.1'
$env:DB_PORT = '15433'
$env:DB_NAME = 'nexus_test'
$env:DB_USER = 'nexus_test'
$env:DB_PASSWORD = 'disposable-nexus-test'
$env:REDIS_URL = 'redis://127.0.0.1:16380/0'
$env:SESSION_COOKIE_SECURE = 'false'
$env:LANGSMITH_TRACING = 'false'
$env:GEMINI_API_KEY = 'disabled-for-test'
Set-Location backend
& $python -m alembic upgrade head
& $python -m alembic current
```

Expect `013b3a2143aa (head)`. Run the read-only SQL in step 2 through `docker exec -it nexus-v2-test-pg psql -U nexus_test -d nexus_test` to verify the extension and index in your test database. If Alembic cannot connect, verify the host port and engine status. Use this terminal only for tests, since its environment overrides local application settings.

## 4. Backend tests with mocked Gemini

In the test terminal from step 3, stay in `backend`. Run a fast feedback pass or the complete suite.

```powershell
$env:NEXUS_RUN_INTEGRATION = '0'
& $python -m pytest tests -ra

$env:NEXUS_RUN_INTEGRATION = '1'
Remove-Item Env:NEXUS_INTEGRATION_MOCK_REDIS -ErrorAction SilentlyContinue
& $python -m pytest tests -ra
```

The first run intentionally skips the PostgreSQL and Redis test. The second should report passing auth, cache, retrieval, citation, supervisor, health, rate policy and research streaming checks, with the integration test collected and passing. Any `FAILED`, unexpected `SKIPPED`, or collection error needs investigation. Use `& $python -m pytest tests/test_postgres_isolation.py -x -vv` to focus on the integration test. For `ModuleNotFoundError: argon2`, repair the active environment in step 1. For connection errors or HTTP 503, check step 3. HTTP 429 from repeated auth tests means the disposable Redis rate-limit window is still active; wait about a minute and rerun.

The integration fixture creates two randomized accounts and uploads synthetic PDFs. Use this query in the test database SQL prompt to verify persisted ownership and indexed evidence without printing PDF text.

```sql
SELECT d.owner_id, d.status, count(DISTINCT d.id) AS documents, count(dc.id) AS chunks
FROM documents d
LEFT JOIN document_pages dp ON dp.document_id = d.id
LEFT JOIN document_chunks dc ON dc.page_id = dp.id
GROUP BY d.owner_id, d.status ORDER BY d.owner_id, d.status;
```

To check that replays did not add a duplicate assistant message, run the following query and expect zero rows.

```sql
SELECT conversation_id, request_id, count(*)
FROM messages WHERE request_id IS NOT NULL
GROUP BY conversation_id, request_id HAVING count(*) > 1;
```

## 5. Frontend lint and production build

Open another VS Code PowerShell terminal, navigate to the root, then run the following. The commands use your existing dependencies. Run `npm.cmd ci` first only when dependencies are missing or the lockfile changed.

```powershell
Set-Location frontend
node --version
npm.cmd run lint
npm.cmd run build
npm.cmd audit --audit-level=high
Test-Path dist/index.html
```

Expect zero lint warnings/errors, a successful TypeScript/Vite build, and `True` for the HTML file. `npm.cmd` avoids PowerShell script execution-policy issues. A dependency or Node error usually means the lockfile install was missed or your Node version is incompatible. CI uses Node 24. The npm audit should finish without a high-severity advisory. A registry timeout is a failed audit attempt, so retry when the registry is reachable. These checks do not access the database. Check the frontend's actual API connection in steps 2 and 8.

## 6. GitHub Actions configuration

Open PowerShell at the repository root. If `actionlint` is installed, run the first command directly. Otherwise install the official Windows binary in a local tools folder and invoke it by its full path.

```powershell
actionlint .github/workflows/ci.yml
git diff --check
```

Both commands succeed quietly. If actionlint identifies a line or job expression, open [.github/workflows/ci.yml](../.github/workflows/ci.yml), fix the line and repeat the commands. The workflow starts separate PostgreSQL/pgvector and Redis services, migrates `nexus_test`, runs the test suite and benchmark, and runs lint and build for React. Before an authorized release, open the repository in GitHub, click **Actions ? NexusAI CI**, open the run for the proposed commit, and check that the backend and frontend jobs are green. An unpushed local run cannot appear there. The local YAML check does not use a DB; step 3 verifies the service assumptions separately.

## 7. Create a synthetic PDF

From a PowerShell terminal in the repository root with the shared environment available, run:

```powershell
$python = (Resolve-Path '..\semantic-search-learning\.venv\Scripts\python.exe').Path
@'
import tempfile
from pathlib import Path
from uuid import uuid4
import pymupdf

path = Path(tempfile.gettempdir()) / f"NexusDemo-{uuid4().hex[:8]}.pdf"
with pymupdf.open() as pdf:
    page = pdf.new_page()
    page.insert_text((72, 72), "Orchid Library opens at 09:00. A reading pass costs 3 credits.")
    pdf.save(path)
print(path)
'@ | & $python -
```

Expect a path ending in `.pdf`. Open it in your PDF reader and check for the Orchid Library sentence. If `pymupdf` cannot import, check the selected environment and install the backend requirements. Nothing is written to the database until you upload.

## 8. Browser demonstration

Start the loopback stack from step 2. Open `http://localhost:5173` in Edge or Chrome. Use two browser profiles, or a normal and an InPrivate window, so each account has its own cookie.

1. Click **Create an account**. Register `orchid-demo-a@example.com` with a new disposable password of at least 12 characters. Use another email suffix if it already exists. Expect the workspace and the signed-in email. Reload to verify session restoration. In the other window, create **B** with a separate demo email. Verify B starts with an empty library.
2. In **A**, open **Documents**. Enter **Orchid Library Demo**, select the PDF from step 7, and click **Upload Document**. Expect a processed document with one page. Click **Index** and wait for indexed status. In **B**, reload **Documents** and confirm that A's title is absent.
3. In **A**, open **Workspace** and select **Orchid Library Demo**. For a model-backed demo with your key and quota available, select **Quick Chat**, enter `When does Orchid Library open and how much is a reading pass?`, and click the send button. Expect `09:00` and `3 credits`, a page 1 citation, and a persisted conversation. Select **Deep Research** and ask `Summarize the Orchid Library opening time and reading pass price with citations.` Expect actual stage events and either a validated answer or the workflow's evidence/verification status.
4. Start a separate Deep Research request and click **Cancel research** while stages are still running. Expect **Cancelled** or a completed answer if completion won the race. If a connection is interrupted before a final frame, use **Reconnect to this request**. Reload the conversation to check that a completed exchange appears once.
5. For a completed answer, click **Download PDF Report** and open the downloaded file. Confirm the synthetic question and answer are correct. Open **Analytics** to inspect your counts and model metrics. Open **Settings** to see PostgreSQL and Redis connected. Sign out, reload, and check that the login form is shown and the workspace requires a session.

If the button is disabled, check the selected file, title and pending operation. A scan-only PDF may have no searchable text. Indexing can require a first model download and local disk space. In a credential-free demo, leave live generation untested and show the mocked integration result instead. For Gemini 429, stop retrying until quota is available. For 503 or stalled steps, check `/api/ready` and the backend logs. A report route showing 401 usually means the session expired.

In the demo PostgreSQL SQL prompt from step 2, verify the expected owner relationships and status. Replace the example email when you used another suffix.

```sql
SELECT d.id, d.title, d.status, d.page_count, count(dc.id) AS chunks
FROM documents d JOIN users u ON u.id = d.owner_id
LEFT JOIN document_pages p ON p.document_id = d.id
LEFT JOIN document_chunks dc ON dc.page_id = p.id
WHERE u.email = 'orchid-demo-a@example.com'
GROUP BY d.id ORDER BY d.id;
SELECT c.id, m.role, m.mode, m.cached,
       m.response_data ->> 'verification_status' AS verification,
       m.response_data ->> 'answer_model' AS answer_model
FROM messages m JOIN conversations c ON c.id = m.conversation_id
JOIN users u ON u.id = c.owner_id
WHERE u.email = 'orchid-demo-a@example.com'
ORDER BY c.id, m.id;
```

The first query should show one owned PDF with at least one chunk after indexing. The second should show paired role rows for completed exchanges. A cancellation that precedes commit leaves no new pair. A report is derived from the assistant message and has no separate reports table.

### Optional offline embedding check

In the test PowerShell terminal from step 3, stay in `backend`. Use this check after the MiniLM model has already been cached on your machine.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
& $python -c "from app.services.embedding_service import generate_query_embedding; print(len(generate_query_embedding('Orchid Library opening hours')))"
```

Expect `384`. An offline-cache notice is expected. A missing local model should fail without a download. To check stored shape after indexing an owned synthetic PDF, run `SELECT DISTINCT vector_dims(embedding) FROM document_chunks;` in its test database. Expect one row with `384` once there are indexed chunks.

## 9. API auth, CSRF and session checks

From a PowerShell terminal at the repository root, use the browser-created synthetic account from step 8. Use the same hostname as the browser. Type the disposable password only when prompted; these commands keep the token in variables instead of printing it.

```powershell
$site = 'http://localhost:5173'
curl.exe -s -o NUL -w '%{http_code}' "$site/api/documents"
curl.exe -s -o NUL -w '%{http_code}' -H 'Host: unrelated.example' 'http://127.0.0.1:8082/api/live'

$credential = Get-Credential -UserName 'orchid-demo-a@example.com' -Message 'Disposable NexusAI login'
$body = @{ email = $credential.UserName; password = $credential.GetNetworkCredential().Password } | ConvertTo-Json
$login = Invoke-RestMethod "$site/api/auth/login" -Method Post -ContentType 'application/json' -Body $body -Headers @{ 'X-CSRF-Token' = '1' } -SessionVariable nexusSession
(Invoke-RestMethod "$site/api/auth/me" -WebSession $nexusSession).user.email
try {
  Invoke-WebRequest "$site/api/conversations" -Method Post -ContentType 'application/json' -Body '{"title":"CSRF check"}' -WebSession $nexusSession -UseBasicParsing
} catch { [int]$_.Exception.Response.StatusCode }
(Invoke-WebRequest "$site/api/auth/logout" -Method Post -Headers @{ 'X-CSRF-Token' = $login.csrf_token } -WebSession $nexusSession -UseBasicParsing).StatusCode
try {
  Invoke-WebRequest "$site/api/auth/me" -WebSession $nexusSession -UseBasicParsing
} catch { [int]$_.Exception.Response.StatusCode }
```

Expect 401 without a session, 400 for the foreign Host header, the account email for a valid session, 403 on the protected write without CSRF, 204 on logout, then 401. If login gives 403, check the bootstrap header. If you get 429, wait out the rate-limit window. For network errors, check step 2 first.

The safe SQL query below verifies the account has an Argon2id password record and allows you to compare active sessions before login and after logout. Other browser sessions can still contribute to the count.

```sql
SELECT u.email, u.password_hash LIKE '$argon2id$%' AS argon2id,
       count(s.user_id) FILTER (WHERE s.expires_at > now()) AS active_sessions
FROM users u LEFT JOIN user_sessions s ON s.user_id = u.id
WHERE u.email = 'orchid-demo-a@example.com'
GROUP BY u.id;
```

## 10. Benchmark

In the PowerShell terminal configured in step 3, stay in `backend` and run:

```powershell
& $python -m app.retrieval_eval --k 4 --runs 5
```

Expect JSON for eight queries over 1,600 synthetic rows and two ranking strategies. Recall, precision, and MRR should match the labeled set on a successful reference run. Verify `hnsw_in_plan` is false for exact and true for owner-partial HNSW. Timings vary; compare shape and scope, then record observed numbers with the host/date. If PostgreSQL reports that the vector type or access method is missing, repeat the pgvector extension check in step 3. The runner uses temporary data and leaves no benchmark rows in the application tables.

```sql
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT amname FROM pg_am WHERE amname = 'hnsw';
```

See [BENCHMARKS.md](BENCHMARKS.md) for recorded runs and their limitations.

## 11. Legacy ownership preview

This procedure applies only to an upgraded database with known V1 ownership. Open PowerShell at the root, start the app, and register the intended owner. First preview the assignment.

```powershell
docker compose --env-file backend/.env exec backend python -m app.backfill_ownership --email 'orchid-demo-a@example.com'
```

It prints counts and the destination user ID. In psql, compare the counts with:

```sql
SELECT count(*) FROM documents WHERE owner_id IS NULL;
SELECT count(*) FROM conversations WHERE owner_id IS NULL;
```

Preview should leave both counts unchanged. Only after confirming that **all** unowned data belongs to the chosen account and after taking a backup, repeat the preview command with `--apply`. Then verify the null counts and the ownership queries in step 8. A missing account requires registration first. A duplicate file for that account can block the update; inspect the conflict without deleting any record. Multiple legacy owners require an explicit assignment plan.
