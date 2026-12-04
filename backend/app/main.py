
from fastapi import FastAPI

from app.cache import check_redis

from app.routers import (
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
    version="0.9.0"
)


# Register API routers

app.include_router(documents.router)

app.include_router(search.router)

app.include_router(chat.router)

app.include_router(agents.router)

app.include_router(conversations.router)

app.include_router(reports.router)

app.include_router(analytics.router)


@app.get("/")
def home():

    return {
        "message": "Welcome to NexusAI",
        "version": "0.9.0"
    }


@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "service": "NexusAI Backend",
        "redis": (
            "connected"
            if check_redis()
            else "unavailable"
        )
    }
