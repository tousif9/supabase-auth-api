"""The guard: one dependency that every protected route uses.

A route that declares `user: CurrentUser = Depends(require_user)` only runs
after the token has been extracted and verified with Supabase. If anything is
wrong, the request is stopped here with a 401 and the route body never runs.
"""

from dataclasses import dataclass
from datetime import datetime

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.errors import SERVICE_UNAVAILABLE, ApiError, is_service_unavailable

TOKEN_REQUIRED = "Access token required"
INVALID_TOKEN = "Invalid or expired token"
CHALLENGE = {"WWW-Authenticate": "Bearer"}

# Registers the "Authorize" padlock in Swagger UI. auto_error=False so a missing or
# malformed header reaches our own 401 message instead of FastAPI's default 403.
bearer_scheme = HTTPBearer(
    auto_error=False,
    bearerFormat="JWT",
    description="Paste the access_token from POST /auth/login (without the word Bearer).",
)


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str | None
    created_at: datetime
    app_metadata: dict
    token: str  # kept so /auth/logout can end this exact session


def token_from(credentials: HTTPAuthorizationCredentials | None) -> str | None:
    """Return the token from a parsed 'Bearer <token>' header, or None if it is missing or malformed."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    token = credentials.credentials.strip()
    if not token or " " in token:
        return None
    return token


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


def require_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    token = token_from(credentials)
    if token is None:
        raise ApiError(401, TOKEN_REQUIRED, headers=CHALLENGE)
    return verify_token(request, token)


def require_admin(user: CurrentUser = Depends(require_user)) -> CurrentUser:
    """401 means "I don't know you". 403 means "I know you, and no".

    The role is read from app_metadata, which only the project owner can change.
    user_metadata is never used for this, because users can edit their own.
    """
    if user.app_metadata.get("role") != "admin":
        raise ApiError(403, "Admins only")
    return user
