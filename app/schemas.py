"""Request bodies."""

from pydantic import BaseModel, Field


class Credentials(BaseModel):
    # Optional on purpose: a missing field must give our own 400 message, not a validation error.
    email: str | None = Field(default=None, examples=["test@example.com"])
    password: str | None = Field(default=None, examples=["password123"])

    def cleaned(self) -> tuple[str, str] | None:
        """Return (email, password) or None when either is missing or blank."""
        email = (self.email or "").strip()
        password = self.password or ""
        if not email or not password.strip():
            return None
        return email, password


class RefreshRequest(BaseModel):
    refresh_token: str | None = Field(default=None, examples=["paste-the-refresh_token-from-login"])
