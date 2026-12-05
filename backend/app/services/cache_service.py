
import json
import hashlib
import logging

from redis.exceptions import RedisError

from sqlalchemy import select

from app.cache import redis_client

from app.models import User

from app.config import (
    CACHE_ENABLED,
    CACHE_TTL_SECONDS,
    LLM_MODEL
)


logger = logging.getLogger(__name__)


def build_cache_key(
    db,
    question,
    mode,
    document_id,
    top_k,
    conversation_id,
    *,
    owner_id
):

    if not CACHE_ENABLED:
        return None

    revision = db.scalar(select(User.corpus_revision).where(User.id == owner_id))
    if revision is None:
        return None

    payload = {
        "cache_version": 4,
        "owner_id": owner_id,
        "conversation_id": conversation_id,
        "question": question.strip(),
        "mode": mode,
        "model": LLM_MODEL,
        "document_id": document_id,
        "top_k": top_k,
        "corpus_revision": revision
    }

    serialized = json.dumps(
        payload,
        sort_keys=True
    )

    fingerprint = hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()

    return f"nexusai:response:{fingerprint}"


def get_cached_response(key):

    if key is None:
        return None

    try:

        value = redis_client.get(key)

        if value is None:
            return None

        response = json.loads(value)
        return response if isinstance(response, dict) else None

    except (RedisError, ValueError):

        logger.warning(
            "Unable to read response cache"
        )

        return None


def cache_response(key, response):

    if key is None:
        return

    # Do not cache unsuccessful AI responses
    if response.get("insufficient_evidence"):
        return

    if response.get("verification_status") == "failed":
        return

    try:

        redis_client.set(
            key,
            json.dumps(response),
            ex=CACHE_TTL_SECONDS
        )

    except RedisError:

        logger.warning(
            "Unable to write response cache"
        )
