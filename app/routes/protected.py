"""Routes that need an access token in the Authorization header."""

from fastapi import APIRouter, Header

from app.errors import ApiError

router = APIRouter(prefix="/protected", tags=["Protected"])

TOKEN_REQUIRED = "Access token required"


def extract_bearer_token(authorization: str | None) -> str | None:
    """Return the token from 'Bearer <token>', or None if the header is missing or malformed."""
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


@router.get("/profile", summary="Read private user profile data")
def profile(authorization: str | None = Header(default=None)):
    token = extract_bearer_token(authorization)
    if token is None:
        raise ApiError(401, TOKEN_REQUIRED, headers={"WWW-Authenticate": "Bearer"})
    # Stage 2: a token was presented. Stage 3 asks Supabase whether it is real.
    return {"message": "Token received. It is not verified yet."}
