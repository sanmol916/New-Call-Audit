"""Single-owner auth with signed HttpOnly cookies.

One shared OWNER_PASSWORD. POST /api/login sets a signed session cookie. All
mutating routes require it. Why itsdangerous and not JWT: it ships with
starlette already, no extra dep, and the threat model (one owner, one
password) doesn't need anything fancier.
"""

from __future__ import annotations

import hmac
from typing import Optional

from fastapi import Cookie, HTTPException, Response
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from .config import settings

COOKIE_NAME = "audit_session"
SESSION_MAX_AGE = 60 * 60 * 24 * 14  # 14 days


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.session_secret, salt="audit-session")


def issue_session(response: Response) -> None:
    token = _serializer().dumps({"role": "owner"})
    # In prod (https frontend) we need samesite=none + secure for cross-site cookies.
    samesite = "none" if settings.frontend_origin.startswith("https") else "lax"
    secure = settings.frontend_origin.startswith("https")
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
    )


def clear_session(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/")


def _verify(token: Optional[str]) -> Optional[dict]:
    if not token:
        return None
    try:
        return _serializer().loads(token, max_age=SESSION_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None


def require_auth(audit_session: Optional[str] = Cookie(default=None)) -> dict:
    """FastAPI dependency. Drop into any route that needs auth."""
    # If no password is set, auth is disabled (local dev convenience).
    if not settings.auth_enabled:
        return {"role": "owner", "auth_disabled": True}
    data = _verify(audit_session)
    if not data:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return data


def check_password(plain: str) -> bool:
    """Constant-time compare. Empty configured password = no login allowed."""
    if not settings.owner_password:
        return False
    return hmac.compare_digest(plain.encode(), settings.owner_password.encode())
