
from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.routers import documents, search


app = FastAPI(
    title="NexusAI API",
    description="Multi-Agent Research Assistant",
    version="0.4.0"
)


# Register document endpoints
app.include_router(documents.router)

app.include_router(search.router)


class ChatRequest(BaseModel):

    question: str = Field(min_length=1)


@app.get("/")
def home():

    return {
        "message": "Welcome to NexusAI",
        "version": "0.3.0"
    }


@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "service": "NexusAI Backend"
    }


@app.post("/api/chat")
def chat(request: ChatRequest):

    return {
        "question": request.question,
        "answer": "AI integration coming soon.",
        "status": "success"
    }

