
from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.config import SESSION_COOKIE_SECURE

from app.services.health import readiness

from app.routers import (
    auth,
    documents,
    search,
    chat,
    agents,
    conversations,
    reports,
    analytics
)


app = FastAPI(
    title="NexusAI API",
    description="Multi-Agent Research Assistant",
    version="2.0.0",
    docs_url=None if SESSION_COOKIE_SECURE else "/docs",
    redoc_url=None if SESSION_COOKIE_SECURE else "/redoc",
    openapi_url=None if SESSION_COOKIE_SECURE else "/openapi.json"
)


app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


# Register API routers

app.include_router(auth.router)
app.include_router(documents.router)

app.include_router(search.router)

app.include_router(chat.router)

app.include_router(agents.router)

app.include_router(conversations.router)

app.include_router(reports.router)

app.include_router(analytics.router)


@app.middleware("http")
async def prevent_private_response_caching(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, error: RequestValidationError):
    if request.url.path.startswith("/api/auth/"):
        return JSONResponse(
            status_code=422,
            content={"detail": "Enter a valid email and password (registration requires 12 to 128 characters)."},
        )
    return await request_validation_exception_handler(request, error)


@app.get("/")
def home():

    return {
        "message": "Welcome to NexusAI",
        "version": "2.0.0"
    }


@app.get("/api/live")
def liveness():
    return {"status": "alive"}


@app.get("/api/health")
def health_check():
    return {"service": "NexusAI Backend", **readiness()}


@app.get("/api/ready", responses={503: {"description": "A required service or schema is unavailable"}})
def ready_check():
    report = readiness()
    return JSONResponse(report, status_code=200 if report["status"] == "ready" else 503)
