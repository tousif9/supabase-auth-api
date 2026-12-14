"""Sign up, log in, refresh and log out. Supabase stores and hashes passwords; this code never does."""

from fastapi import APIRouter, Depends, Request, Response, status

from app.auth_guard import CurrentUser, require_user
from app.docs import LOGIN_OK, MISSING_INPUT, REFRESH_OK, SIGNUP_OK, UNAUTHORIZED, UNAVAILABLE, error
from app.errors import SERVICE_UNAVAILABLE, ApiError, is_service_unavailable
from app.schemas import Credentials, RefreshRequest

router = APIRouter(prefix="/auth", tags=["Auth"])

MISSING_FIELDS = "Email and password are required"


def supabase(request: Request):
    return request.app.state.supabase_factory()


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user account",
    responses={201: SIGNUP_OK, 400: error("Missing input, or rejected by Supabase (e.g. already registered)", "User already registered"), 503: UNAVAILABLE},
)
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


@router.post(
    "/login",
    summary="Log in and receive an access token (JWT)",
    responses={
        200: LOGIN_OK,
        400: MISSING_INPUT,
        401: error("Wrong email or password", "Invalid login credentials"),
        429: error("Too many failed attempts for this email", "Too many failed login attempts. Try again in 15 minutes."),
        503: UNAVAILABLE,
    },
)
def login(body: Credentials, request: Request):
    values = body.cleaned()
    if values is None:
        raise ApiError(400, MISSING_FIELDS)
    email, password = values
    limiter = request.app.state.login_limiter
    wait = limiter.retry_after(email)
    if wait is not None:
        minutes = max(1, round(wait / 60))
        raise ApiError(
            429,
            f"Too many failed login attempts. Try again in {minutes} minute{'s' if minutes != 1 else ''}.",
            headers={"Retry-After": str(wait)},
        )
    try:
        result = supabase(request).auth.sign_in_with_password({"email": email, "password": password})
    except Exception as exc:
        if is_service_unavailable(exc):
            raise ApiError(503, SERVICE_UNAVAILABLE)
        # Same message for a wrong password and an unknown email, so nobody can probe which emails exist.
        limiter.record_failure(email)
        raise ApiError(401, "Invalid login credentials")
    limiter.reset(email)
    session = result.session
    return {
        "access_token": session.access_token,
        "refresh_token": session.refresh_token,
        "token_type": "bearer",
        "expires_in": session.expires_in,
        "user": {"id": result.user.id, "email": result.user.email},
    }


@router.post(
    "/refresh",
    summary="Swap a refresh token for a new access token",
    responses={
        200: REFRESH_OK,
        400: error("No refresh token sent", "refresh_token is required"),
        401: error("Refresh token is invalid, used or revoked", "Invalid or expired refresh token"),
        503: UNAVAILABLE,
    },
)
def refresh(body: RefreshRequest, request: Request):
    """Access tokens are short-lived (1 hour by default) so a stolen one stops working soon.
    The refresh token lets a client get a new one without asking for the password again."""
    refresh_token = (body.refresh_token or "").strip()
    if not refresh_token:
        raise ApiError(400, "refresh_token is required")
    try:
        result = supabase(request).auth.refresh_session(refresh_token)
    except Exception as exc:
        if is_service_unavailable(exc):
            raise ApiError(503, SERVICE_UNAVAILABLE)
        raise ApiError(401, "Invalid or expired refresh token")
    session = result.session
    return {
        "access_token": session.access_token,
        "refresh_token": session.refresh_token,
        "token_type": "bearer",
        "expires_in": session.expires_in,
    }


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="End the current session",
    responses={401: UNAUTHORIZED, 503: UNAVAILABLE},
)
def logout(request: Request, user: CurrentUser = Depends(require_user)):
    try:
        # The server has no stored session, so it signs out the session that belongs to
        # this token. Supabase revokes its refresh token. This call only needs the user's
        # own token, not the service_role key.
        supabase(request).auth.admin.sign_out(user.token, "local")
    except Exception as exc:
        if is_service_unavailable(exc):
            raise ApiError(503, SERVICE_UNAVAILABLE)
        raise ApiError(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    return Response(status_code=status.HTTP_204_NO_CONTENT)
