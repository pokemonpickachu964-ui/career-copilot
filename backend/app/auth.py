"""Password hashing, JWT issuing and request guards."""
import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User

hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)
log = logging.getLogger("careercopilot.auth")

# in-memory login rate limit: email -> list of attempt timestamps
_ATTEMPTS: dict[str, list[float]] = {}
_WINDOW = 900.0
_MAX_ATTEMPTS = 8


def hash_password(raw: str) -> str:
    return hasher.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    try:
        return hasher.verify(hashed, raw)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def _make_token(user_id: int, kind: str, minutes: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": kind,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.get_jwt_secret(), algorithm=settings.JWT_ALGORITHM)


def issue_tokens(user_id: int) -> dict:
    return {
        "access_token": _make_token(user_id, "access", settings.ACCESS_TOKEN_MINUTES),
        "refresh_token": _make_token(user_id, "refresh", settings.REFRESH_TOKEN_DAYS * 1440),
        "token_type": "bearer",
    }


def decode_token(token: str, expected: str = "access") -> int:
    try:
        payload = jwt.decode(token, settings.get_jwt_secret(), algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired, please sign in again")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload.get("type") != expected:
        raise HTTPException(status_code=401, detail="Wrong token type")
    try:
        return int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid token subject")


def check_rate_limit(email: str) -> None:
    now = time.time()
    window = [t for t in _ATTEMPTS.get(email, []) if now - t < _WINDOW]
    if len(window) >= _MAX_ATTEMPTS:
        _ATTEMPTS[email] = window
        raise HTTPException(
            status_code=429,
            detail="Too many failed sign-in attempts. Try again in about 15 minutes.",
        )
    _ATTEMPTS[email] = window


def note_failure(email: str) -> None:
    _ATTEMPTS.setdefault(email, []).append(time.time())


def clear_failures(email: str) -> None:
    _ATTEMPTS.pop(email, None)


def _token_from_request(request: Request, creds: Optional[HTTPAuthorizationCredentials]) -> str | None:
    """Authorization: Bearer <token> is the contract; X-Access-Token is a fallback for proxies
    or embedded frames that drop the Authorization header."""
    if creds is not None and creds.credentials:
        return creds.credentials
    header = request.headers.get("x-access-token") or ""
    return header.strip() or None


def current_user(
    request: Request,
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    token = _token_from_request(request, creds)
    if not token:
        log.info("auth_missing", extra={"extra_fields": {
            "path": request.url.path,
            "has_authorization": bool(request.headers.get("authorization")),
            "has_x_access": bool(request.headers.get("x-access-token"))}})
        raise HTTPException(status_code=401, detail="Sign in to continue")
    try:
        user_id = decode_token(token, "access")
    except HTTPException as exc:
        log.info("auth_rejected", extra={"extra_fields": {
            "path": request.url.path, "reason": exc.detail,
            "has_authorization": bool(request.headers.get("authorization")),
            "token_len": len(token)}})
        raise
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    return user


def require_role(*roles: str):
    def guard(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="You do not have access to this resource")
        return user
    return guard


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
