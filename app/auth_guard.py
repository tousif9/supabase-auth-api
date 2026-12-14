"""The guard: one dependency that every protected route uses.

A route that declares `user: CurrentUser = Depends(require_user)` only runs
after the token has been extracted and verified with Supabase. If anything is
wrong, the request is stopped here with a 401 and the route body never runs.
"""

from dataclasses import dataclass
from datetime import datetime

from fastapi import Header, Request

from app.errors import SERVICE_UNAVAILABLE, ApiError, is_service_unavailable

TOKEN_REQUIRED = "Access token required"
INVALID_TOKEN = "Invalid or expired token"
CHALLENGE = {"WWW-Authenticate": "Bearer"}


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str | None
    created_at: datetime
    app_metadata: dict
    token: str  # kept so /auth/logout can end this exact session


def extract_bearer_token(authorization: str | None) -> str | None:
    """Return the token from 'Bearer <token>', or None if the header is missing or malformed."""
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


def verify_token(request: Request, token: str) -> CurrentUser:
    try:
        result = request.app.state.supabase_factory().auth.get_user(token)
    except Exception as exc:
        if is_service_unavailable(exc):
            raise ApiError(503, SERVICE_UNAVAILABLE)
        raise ApiError(401, INVALID_TOKEN, headers=CHALLENGE)
    if result is None or result.user is None:
        raise ApiError(401, INVALID_TOKEN, headers=CHALLENGE)
    user = result.user
    return CurrentUser(
        id=user.id, email=user.email, created_at=user.created_at,
        app_metadata=dict(user.app_metadata or {}), token=token,
    )


def require_user(request: Request, authorization: str | None = Header(default=None)) -> CurrentUser:
    token = extract_bearer_token(authorization)
    if token is None:
        raise ApiError(401, TOKEN_REQUIRED, headers=CHALLENGE)
    return verify_token(request, token)
