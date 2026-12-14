"""Swagger polish: document the real error responses and hide FastAPI's unused 422."""

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

ERROR_SCHEMA = {"type": "object", "properties": {"error": {"type": "string"}}}


def error(description: str, example: str) -> dict:
    return {"description": description, "content": {"application/json": {"schema": ERROR_SCHEMA, "example": {"error": example}}}}


def ok(description: str, example: dict) -> dict:
    return {"description": description, "content": {"application/json": {"example": example}}}


USER_ID = "3f1c2a9e-5b7d-4c1e-9a2f-8d6b4e0c7a51"
TOKEN = "eyJhbGciOiJIUzI1NiIsImtpZCI6Ii4uLiJ9.eyJzdWIiOiIuLi4ifQ.signature"

SIGNUP_OK = ok("Account created. The user object comes from Supabase.", {"user": {
    "id": USER_ID, "email": "test@example.com", "aud": "authenticated", "role": "authenticated",
    "app_metadata": {"provider": "email", "providers": ["email"]}, "user_metadata": {},
    "created_at": "2026-12-15T01:06:00.000000Z",
}})
LOGIN_OK = ok("Logged in. Send access_token as 'Authorization: Bearer <token>'.", {
    "access_token": TOKEN, "refresh_token": "v1.refresh-token-value", "token_type": "bearer",
    "expires_in": 3600, "user": {"id": USER_ID, "email": "test@example.com"},
})
REFRESH_OK = ok("New tokens. The old refresh token no longer works.", {
    "access_token": TOKEN, "refresh_token": "v1.new-refresh-token-value", "token_type": "bearer", "expires_in": 3600,
})
PUBLIC_OK = ok("Public data, no token needed", {"message": "Welcome stranger! This info is public."})
PROFILE_OK = ok("The verified user's profile", {"id": USER_ID, "email": "test@example.com", "created_at": "2026-12-15T01:06:00+00:00"})
DASHBOARD_OK = ok("Same guard, different route", {"message": "Welcome to your dashboard, test@example.com", "user_id": USER_ID})
ADMIN_OK = ok("Only for users whose app_metadata.role is admin", {"message": "Hello admin test@example.com"})

MISSING_INPUT = error("Email or password missing", "Email and password are required")
UNAUTHORIZED = error("Token missing, malformed, invalid or expired", "Invalid or expired token")
UNAVAILABLE = error("Supabase could not be reached", "Authentication service is unavailable. Try again shortly.")


def use_custom_openapi(app: FastAPI) -> None:
    def openapi():
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(title=app.title, version=app.version, description=app.description, routes=app.routes)
        for path in schema["paths"].values():
            for operation in path.values():
                operation.get("responses", {}).pop("422", None)
        for name in ("HTTPValidationError", "ValidationError"):
            schema.get("components", {}).get("schemas", {}).pop(name, None)
        app.openapi_schema = schema
        return schema

    app.openapi = openapi
