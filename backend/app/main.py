
from fastapi import FastAPI

from app.routers import (
    documents,
    search,
    chat,
    agents
)

from app.routers import (
    documents,
    search,
    chat,
    agents,
    conversations
)

from app.cache import check_redis


app = FastAPI(
    title="NexusAI API",
    description="Multi-Agent Research Assistant",
    version="0.6.0"
)


app.include_router(documents.router)

app.include_router(search.router)

app.include_router(chat.router)

app.include_router(agents.router)

app.include_router(conversations.router)


@app.get("/")
def home():

    return {
        "message": "Welcome to NexusAI",
        "version": "0.7.0"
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