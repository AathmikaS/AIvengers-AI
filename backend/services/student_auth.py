"""Student-owner and administrator token helpers for the prototype API."""

from __future__ import annotations

import hashlib
import hmac
import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database import get_db
from backend.services.student_service import get_student


bearer = HTTPBearer(auto_error=False)


def new_access_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def require_student_owner(
    student_id: int,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> None:
    supplied = credentials.credentials if credentials else ""
    if not supplied:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid student access token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    student = get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    stored = student.access_token_hash or ""
    if not stored or not hmac.compare_digest(token_hash(supplied), stored):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid student access token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> None:
    expected = settings.admin_api_token
    supplied = credentials.credentials if credentials else ""
    if not expected or not supplied or not hmac.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A configured administrator bearer token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )
