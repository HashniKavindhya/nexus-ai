from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.cache import check_redis
from app.database import engine
from app.services.llm_service import circuits


def readiness():
    postgres = "unavailable"
    schema = "unverified"
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            postgres = "connected"
            connection.execute(text("SELECT corpus_revision FROM users LIMIT 0"))
            connection.execute(text("SELECT request_id FROM messages LIMIT 0"))
            schema = "ready"
    except SQLAlchemyError:
        if postgres == "connected":
            schema = "unavailable"

    redis = "connected" if check_redis() else "unavailable"
    ready = postgres == "connected" and schema == "ready" and redis == "connected"
    return {
        "status": "ready" if ready else "degraded",
        "postgres": postgres,
        "schema": schema,
        "redis": redis,
        "llm": circuits.observed_health(),
    }
