"""A stand-in for Supabase Auth, so the tests run without a network or a real project.

It returns the SDK's real User and Session types and raises the SDK's real error
classes, so the routes are tested against the same shapes Supabase sends back.
"""

import itertools
from datetime import datetime, timezone

from supabase_auth.errors import AuthApiError, AuthRetryableError, AuthWeakPasswordError
from supabase_auth.types import AuthResponse, Session, User, UserResponse


class FakeAuthServer:
    def __init__(self):
        self.users: dict[str, dict] = {}  # email -> {"user": User, "password": str}
        self.tokens: dict[str, str] = {}  # access token -> email
        self.refresh_tokens: dict[str, str] = {}  # refresh token -> email
        self.revoked: set[str] = set()
        self.down = False
        self.counter = itertools.count(1)

    def factory(self):
        return FakeClient(self)

    def issue_session(self, email: str) -> Session:
        n = next(self.counter)
        access, refresh = f"access-{n}", f"refresh-{n}"
        self.tokens[access] = email
        self.refresh_tokens[refresh] = email
        return Session(
            access_token=access, refresh_token=refresh, expires_in=3600, token_type="bearer",
            user=self.users[email]["user"],
        )

    def check_up(self):
        if self.down:
            raise AuthRetryableError("Connection refused", 0)


class FakeClient:
    def __init__(self, server: FakeAuthServer):
        self.auth = FakeAuth(server)


class FakeAdmin:
    def __init__(self, server: FakeAuthServer):
        self.server = server

    def sign_out(self, jwt: str, scope: str = "global") -> None:
        self.server.check_up()
        if jwt not in self.server.tokens or jwt in self.server.revoked:
            raise AuthApiError("invalid JWT", 401, "bad_jwt")
        self.server.revoked.add(jwt)


class FakeAuth:
    def __init__(self, server: FakeAuthServer):
        self.server = server
        self.admin = FakeAdmin(server)

    def sign_up(self, credentials: dict) -> AuthResponse:
        self.server.check_up()
        email, password = credentials["email"], credentials["password"]
        if "@" not in email:
            raise AuthApiError("Unable to validate email address: invalid format", 400, "validation_failed")
        if len(password) < 6:
            raise AuthWeakPasswordError("Password should be at least 6 characters.", 422, ["length"])
        if email in self.server.users:
            raise AuthApiError("User already registered", 422, "user_already_exists")
        user = User(
            id=f"00000000-0000-4000-8000-{len(self.server.users) + 1:012d}", email=email,
            app_metadata={"provider": "email"}, user_metadata={}, aud="authenticated",
            created_at=datetime(2026, 12, 14, 15, 0, tzinfo=timezone.utc), role="authenticated",
        )
        self.server.users[email] = {"user": user, "password": password}
        return AuthResponse(user=user, session=self.server.issue_session(email))

    def sign_in_with_password(self, credentials: dict) -> AuthResponse:
        self.server.check_up()
        record = self.server.users.get(credentials["email"])
        if record is None or record["password"] != credentials["password"]:
            raise AuthApiError("Invalid login credentials", 400, "invalid_credentials")
        session = self.server.issue_session(credentials["email"])
        return AuthResponse(user=record["user"], session=session)

    def refresh_session(self, refresh_token: str | None = None) -> AuthResponse:
        self.server.check_up()
        email = self.server.refresh_tokens.pop(refresh_token or "", None)  # each refresh token works once
        if email is None:
            raise AuthApiError("Invalid Refresh Token: Refresh Token Not Found", 400, "refresh_token_not_found")
        session = self.server.issue_session(email)
        return AuthResponse(user=session.user, session=session)

    def get_user(self, jwt: str | None = None) -> UserResponse | None:
        self.server.check_up()
        email = self.server.tokens.get(jwt or "")
        if email is None or jwt in self.server.revoked:
            raise AuthApiError("invalid JWT: unable to parse or verify signature", 403, "bad_jwt")
        return UserResponse(user=self.server.users[email]["user"])
