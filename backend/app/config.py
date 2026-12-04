import os

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import URL


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"]
)
# Document storage settings

UPLOAD_DIR = BASE_DIR / "uploads"

MAX_FILE_SIZE = 20 * 1024 * 1024

MAX_PDF_PAGES = 500

ALLOWED_EXTENSIONS = {".pdf"}

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Embedding and retrieval configuration

EMBEDDING_MODEL = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

EMBEDDING_DIMENSION = 384

EMBEDDING_BATCH_SIZE = 32

CHUNK_SIZE = 190

CHUNK_OVERLAP = 35

DEFAULT_TOP_K = 5

# LLM configuration

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

LLM_MODEL = os.getenv(
    "LLM_MODEL",
    "gemini-4-hydrogen"
)

MAX_CONTEXT_CHARACTERS = 24000

RAG_TOP_K = 5

# Multi-agent configuration

MAX_RESEARCH_TASKS = 3

MAX_AGENT_REVISIONS = 1

AGENT_RECURSION_LIMIT = 20

MAX_AGENT_EVIDENCE = 10

# Redis configuration

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://127.0.0.1:6379/0"
)

CACHE_TTL_SECONDS = int(
    os.getenv("CACHE_TTL_SECONDS", "3600")
)

CACHE_ENABLED = (
    os.getenv("CACHE_ENABLED", "true").lower()
    == "true"
)

# LLM fallback configuration

LLM_FALLBACK_MODELS = [
    model.strip()
    for model in os.getenv(
        "LLM_FALLBACK_MODELS",
        ""
    ).split(",")
    if model.strip()
]

LLM_MAX_OUTPUT_TOKENS = int(
    os.getenv(
        "LLM_MAX_OUTPUT_TOKENS",
        "4096"
    )
)

LLM_FALLBACK_ENABLED = (
    os.getenv(
        "LLM_FALLBACK_ENABLED",
        "true"
    ).lower() == "true"
)