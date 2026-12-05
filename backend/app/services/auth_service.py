import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request, Response
from fastapi.security import APIKeyCookie
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cache import redis_client
from app.config import SESSION_COOKIE_SECURE, SESSION_TTL_SECONDS
from app.database import get_db
from app.models import User, UserSession

COOKIE_NAME = "__Host-nexus_session" if SESSION_COOKIE_SECURE else "nexus_session"
CSRF_HEADER = "X-CSRF-Token"
session_cookie = APIKeyCookie(name=COOKIE_NAME, auto_error=False, scheme_name="NexusSession")
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
password_hasher = PasswordHasher()
dummy_password_hash = password_hasher.hash(secrets.token_urlsafe(32))

RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return count
"""


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except (VerificationError, ValueError):
        return False


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def csrf_token(token: str) -> str:
    return digest(f"csrf:{token}")


def require_browser_request(request: Request) -> None:
    # Cross-origin JavaScript needs a successful CORS preflight to send this
    # header. Ordinary cross-origin forms cannot add it.
    if request.headers.get(CSRF_HEADER) != "1":
        raise HTTPException(403, "CSRF validation failed")


def limit_auth_attempts(request: Request, action: str) -> None:
    address = request.client.host if request.client else "unknown"
    window = 60
    try:
        count = redis_client.eval(
            RATE_LIMIT_SCRIPT, 1, f"nexusai:auth:{action}:{digest(address)}", window
        )
    except RedisError as error:
        raise HTTPException(503, "Authentication temporarily unavailable") from error
    if count > 10:
        raise HTTPException(429, "Too many attempts", headers={"Retry-After": str(window)})


def issue_session(db: Session, response: Response, user: User) -> str:
    token = secrets.token_urlsafe(32)
    db.add(UserSession(
        token_hash=digest(token),
        user_id=user.id,
        expires_at=datetime.now(UTC) + timedelta(seconds=SESSION_TTL_SECONDS),
    ))
    db.commit()
    response.set_cookie(
        COOKIE_NAME, token, max_age=SESSION_TTL_SECONDS, httponly=True,
        secure=SESSION_COOKIE_SECURE, samesite="lax", path="/"
    )
    return csrf_token(token)


def require_session(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    token: Annotated[str | None, Depends(session_cookie)],
) -> UserSession:
    session = None
    if token and len(token) == 43:
        session = db.scalar(select(UserSession).where(
            UserSession.token_hash == digest(token),
            UserSession.expires_at > datetime.now(UTC),
        ))
    if session is None:
        raise HTTPException(401, "Sign in required")
    if request.method not in SAFE_METHODS:
        supplied = request.headers.get(CSRF_HEADER, "").encode()
        if not hmac.compare_digest(supplied, csrf_token(token).encode()):
            raise HTTPException(403, "CSRF validation failed")
    return session


def require_user(session: Annotated[UserSession, Depends(require_session)]) -> User:
    return session.user


CurrentUser = Annotated[User, Depends(require_user)]
