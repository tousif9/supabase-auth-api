"""Routes that need an access token in the Authorization header."""

from fastapi import APIRouter, Header, Request

from app.errors import SERVICE_UNAVAILABLE, ApiError, is_service_unavailable

router = APIRouter(prefix="/protected", tags=["Protected"])

TOKEN_REQUIRED = "Access token required"
INVALID_TOKEN = "Invalid or expired token"


def extract_bearer_token(authorization: str | None) -> str | None:
    """Return the token from 'Bearer <token>', or None if the header is missing or malformed."""
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


@router.get("/profile", summary="Read private user profile data")
def profile(request: Request, authorization: str | None = Header(default=None)):
    token = extract_bearer_token(authorization)
    if token is None:
        raise ApiError(401, TOKEN_REQUIRED, headers={"WWW-Authenticate": "Bearer"})
    try:
        # A network call to Supabase: it checks the signature and expiry, so the answer can be trusted.
        result = request.app.state.supabase_factory().auth.get_user(token)
    except Exception as exc:
        if is_service_unavailable(exc):
            raise ApiError(503, SERVICE_UNAVAILABLE)
        raise ApiError(401, INVALID_TOKEN, headers={"WWW-Authenticate": "Bearer"})
    if result is None or result.user is None:
        raise ApiError(401, INVALID_TOKEN, headers={"WWW-Authenticate": "Bearer"})
    user = result.user
    return {"id": user.id, "email": user.email, "created_at": user.created_at.isoformat()}
