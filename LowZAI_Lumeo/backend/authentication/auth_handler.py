"""Password hashing and JWT authentication helpers for LowZAI."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.config import settings
from backend.database.connection import DatabaseManager, get_db_manager
from backend.models.entities import UserRepository

_bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash password with PBKDF2-HMAC-SHA256 and a 16-byte random salt."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"pbkdf2_sha256${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification against PBKDF2 stored hash."""
    try:
        scheme, salt_b64, digest_b64 = stored_hash.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64.encode())
        expected = base64.b64decode(digest_b64.encode())
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_access_token(subject: str, extra_claims: dict[str, Any] | None = None) -> str:
    """Sign an HS256 JWT token using PyJWT when installed or RFC-7519 HMAC fallback."""
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": now,
        "exp": now + settings.access_token_expire_minutes * 60,
    }
    if extra_claims:
        payload.update(extra_claims)

    try:
        import jwt

        return jwt.encode(
            payload,
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
    except ImportError:
        header = _b64url_encode(
            json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode()
        )
        body = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode())
        signing_input = f"{header}.{body}".encode("ascii")
        sig = hmac.new(
            settings.jwt_secret_key.encode("utf-8"),
            signing_input,
            hashlib.sha256,
        ).digest()
        return f"{header}.{body}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict[str, Any]:
    """Verify HS256 signature and expiration and return token claims."""
    try:
        import jwt

        return jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except ImportError:
        try:
            header_b64, body_b64, sig_b64 = token.split(".")
            signing_input = f"{header_b64}.{body_b64}".encode("ascii")
            expected_sig = hmac.new(
                settings.jwt_secret_key.encode("utf-8"),
                signing_input,
                hashlib.sha256,
            ).digest()
            actual_sig = _b64url_decode(sig_b64)
            if not hmac.compare_digest(expected_sig, actual_sig):
                raise ValueError("Invalid token signature")
            payload = json.loads(_b64url_decode(body_b64).decode("utf-8"))
            if int(payload.get("exp", 0)) < int(time.time()):
                raise ValueError("Token expired")
            return payload
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token",
            ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: DatabaseManager = Depends(get_db_manager),
) -> dict[str, Any] | None:
    """Return authenticated user dict when Authorization Bearer header is valid, else None."""
    if credentials is None or not credentials.credentials:
        return None
    claims = decode_access_token(credentials.credentials)
    user_id = claims.get("sub")
    if not user_id:
        return None
    repo = UserRepository(db)
    return repo.get_by_id(int(user_id))


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: DatabaseManager = Depends(get_db_manager),
) -> dict[str, Any]:
    """Require a valid JWT bearer token and return the current user record."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required",
        )
    claims = decode_access_token(credentials.credentials)
    user_id = claims.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token subject",
        )
    user = UserRepository(db).get_by_id(int(user_id))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found",
        )
    return user
