"""One error shape for every response: {"error": "message"}."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from supabase_auth.errors import AuthError, AuthRetryableError, AuthUnknownError


class ApiError(HTTPException):
    """Raised by routes with the exact status and message the client should see."""

    def __init__(self, status_code: int, message: str, headers: dict[str, str] | None = None):
        super().__init__(status_code=status_code, detail=message, headers=headers)


def is_service_unavailable(exc: Exception) -> bool:
    """True when the problem is reaching Supabase, not the user's input."""
    return isinstance(exc, (AuthRetryableError, AuthUnknownError)) or not isinstance(exc, AuthError)


SERVICE_UNAVAILABLE = "Authentication service is unavailable. Try again shortly."


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"error": exc.detail}, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def bad_body(request: Request, exc: RequestValidationError):
        # FastAPI would answer 422. The brief asks for 400 on bad input.
        return JSONResponse(status_code=400, content={"error": "Request body must be JSON with email and password"})
