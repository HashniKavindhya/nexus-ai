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

SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "28800"))
if SESSION_TTL_SECONDS <= 0:
    raise ValueError("SESSION_TTL_SECONDS must be positive")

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
    "gemini-3.1-flash-lite"
)

MAX_CONTEXT_CHARACTERS = 24000

RAG_TOP_K = 5

# Multi-agent configuration

MAX_RESEARCH_TASKS = 3

MAX_AGENT_REVISIONS = 1

AGENT_RECURSION_LIMIT = 20

MAX_AGENT_EVIDENCE = 10

# Execution policy. SDK retries are disabled in favor of this shared budget.
LLM_TIMEOUT_SECONDS = max(1, int(os.getenv("LLM_TIMEOUT_SECONDS", "12")))
LLM_RETRIES = max(0, min(2, int(os.getenv("LLM_RETRIES", "1"))))
LLM_MAX_ATTEMPTS = max(1, int(os.getenv("LLM_MAX_ATTEMPTS", "8")))
LLM_COOLDOWN_SECONDS = max(1, int(os.getenv("LLM_COOLDOWN_SECONDS", "30")))
LLM_BREAKER_THRESHOLD = max(1, int(os.getenv("LLM_BREAKER_THRESHOLD", "2")))
WORKFLOW_TIMEOUT_SECONDS = max(1, int(os.getenv("WORKFLOW_TIMEOUT_SECONDS", "75")))
MAX_RESEARCH_STREAMS = max(1, int(os.getenv("MAX_RESEARCH_STREAMS", "4")))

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
