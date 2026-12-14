"""Sign up and log in. Supabase stores and hashes passwords; this code never does."""

from fastapi import APIRouter, Request, status

from app.errors import SERVICE_UNAVAILABLE, ApiError, is_service_unavailable
from app.schemas import Credentials

router = APIRouter(prefix="/auth", tags=["Auth"])

MISSING_FIELDS = "Email and password are required"


def supabase(request: Request):
    return request.app.state.supabase_factory()


@router.post("/signup", status_code=status.HTTP_201_CREATED, summary="Create a new user account")
def signup(body: Credentials, request: Request):
    values = body.cleaned()
    if values is None:
        raise ApiError(400, MISSING_FIELDS)
    email, password = values
    try:
        result = supabase(request).auth.sign_up({"email": email, "password": password})
    except Exception as exc:
        if is_service_unavailable(exc):
            raise ApiError(503, SERVICE_UNAVAILABLE)
        # e.g. "User already registered", weak password, invalid email format
        raise ApiError(400, getattr(exc, "message", str(exc)))
    return {"user": result.user.model_dump(mode="json")}


@router.post("/login", summary="Log in and receive an access token (JWT)")
def login(body: Credentials, request: Request):
    values = body.cleaned()
    if values is None:
        raise ApiError(400, MISSING_FIELDS)
    email, password = values
    try:
        result = supabase(request).auth.sign_in_with_password({"email": email, "password": password})
    except Exception as exc:
        if is_service_unavailable(exc):
            raise ApiError(503, SERVICE_UNAVAILABLE)
        # Same message for a wrong password and an unknown email, so nobody can probe which emails exist.
        raise ApiError(401, "Invalid login credentials")
    session = result.session
    return {
        "access_token": session.access_token,
        "refresh_token": session.refresh_token,
        "token_type": "bearer",
        "expires_in": session.expires_in,
        "user": {"id": result.user.id, "email": result.user.email},
    }
