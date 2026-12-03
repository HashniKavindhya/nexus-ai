
import redis

from app.config import REDIS_URL


redis_client = redis.Redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2
)


def check_redis():

    try:
        return redis_client.ping()

    except redis.RedisError:
        return False
