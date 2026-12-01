
from fastapi import FastAPI
from pydantic import BaseModel, Field


# Create the FastAPI application
app = FastAPI(
    title="NexusAI API",
    description="Multi-Agent Research Assistant",
    version="0.1.0"
)


# Define the expected input structure
class ChatRequest(BaseModel):

    question: str = Field(min_length=1)


# Root endpoint
@app.get("/")
def home():

    return {
        "message": "Welcome to NexusAI",
        "version": "0.1.0"
    }


# Health check endpoint
@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "service": "NexusAI Backend"
    }


# Temporary chat endpoint
@app.post("/api/chat")
def chat(request: ChatRequest):

    return {
        "question": request.question,
        "answer": "AI integration coming soon.",
        "status": "success"
    }
