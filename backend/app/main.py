
from fastapi import FastAPI

from app.routers import (
    documents,
    search,
    chat,
    agents
)


app = FastAPI(
    title="NexusAI API",
    description="Multi-Agent Research Assistant",
    version="0.6.0"
)


app.include_router(documents.router)

app.include_router(search.router)

app.include_router(chat.router)

app.include_router(agents.router)


@app.get("/")
def home():

    return {
        "message": "Welcome to NexusAI",
        "version": "0.6.0"
    }


@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "service": "NexusAI Backend"
    }
