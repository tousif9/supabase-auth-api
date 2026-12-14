"""Swagger polish: document the real error responses and hide FastAPI's unused 422."""

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

ERROR_SCHEMA = {"type": "object", "properties": {"error": {"type": "string"}}}


def error(description: str, example: str) -> dict:
    return {"description": description, "content": {"application/json": {"schema": ERROR_SCHEMA, "example": {"error": example}}}}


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
