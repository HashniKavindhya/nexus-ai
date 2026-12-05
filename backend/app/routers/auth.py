from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import SESSION_COOKIE_SECURE
from app.database import get_db
from app.models import User, UserSession
from app.services.auth_service import (
    COOKIE_NAME, csrf_token, digest, dummy_password_hash, hash_password,
    issue_session, limit_auth_attempts, require_browser_request, require_session,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
Database = Annotated[Session, Depends(get_db)]
ActiveSession = Annotated[UserSession, Depends(require_session)]


class Credentials(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)


class Registration(Credentials):
    password: str = Field(min_length=12, max_length=128)


class UserProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


class SessionProfile(BaseModel):
    user: UserProfile
    csrf_token: str


@router.post("/register", status_code=201, response_model=UserProfile)
def register(data: Registration, request: Request, db: Database):
    """Create an account. Send the X-CSRF-Token header with value 1."""
    require_browser_request(request)
    limit_auth_attempts(request, "register")
    user = User(email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, "Unable to register this email") from error
    return user


@router.post("/login", response_model=SessionProfile)
def login(data: Credentials, request: Request, response: Response, db: Database):
    """Start a session. Send the X-CSRF-Token header with value 1."""
    require_browser_request(request)
    limit_auth_attempts(request, "login")
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    password_hash = user.password_hash if user else dummy_password_hash
    if not verify_password(data.password, password_hash) or user is None:
        raise HTTPException(401, "Invalid email or password")

    previous_token = request.cookies.get(COOKIE_NAME)
    if previous_token and len(previous_token) == 43:
        previous_session = db.get(UserSession, digest(previous_token))
        if previous_session is not None:
            db.delete(previous_session)
    token = issue_session(db, response, user)
    return SessionProfile(user=UserProfile.model_validate(user), csrf_token=token)


@router.get("/me", response_model=SessionProfile)
def current_user(request: Request, session: ActiveSession):
    """Restore the account and the CSRF token for authenticated writes."""
    return SessionProfile(
        user=UserProfile.model_validate(session.user),
        csrf_token=csrf_token(request.cookies[COOKIE_NAME]),
    )


@router.post("/logout", status_code=204)
def logout(response: Response, session: ActiveSession, db: Database):
    """Revoke this session using its session-specific X-CSRF-Token."""
    db.delete(session)
    db.commit()
    response.delete_cookie(
        COOKIE_NAME, secure=SESSION_COOKIE_SECURE, httponly=True, samesite="lax"
    )
