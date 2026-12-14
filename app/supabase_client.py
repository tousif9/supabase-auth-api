"""Everything that creates or checks the Supabase connection lives here."""

from collections.abc import Callable

import httpx
from supabase import Client, ClientOptions, create_client

SupabaseFactory = Callable[[], Client]


def make_factory(url: str, key: str) -> SupabaseFactory:
    """Return a function that builds a fresh Supabase client.

    A new client per request matters on a server: the SDK keeps the last
    signed-in session inside the client object, so one shared client would
    end up holding one user's session while serving everybody else.
    """

    def factory() -> Client:
        return create_client(
            url,
            key,
            options=ClientOptions(persist_session=False, auto_refresh_token=False),
        )

    return factory


def check_connection(url: str, key: str) -> str | None:
    """Ping Supabase Auth's health endpoint. Return None if it answers, else the reason."""
    try:
        response = httpx.get(f"{url.rstrip('/')}/auth/v1/health", headers={"apikey": key}, timeout=5)
    except httpx.HTTPError as exc:
        return f"{type(exc).__name__}: {exc}"
    if response.status_code != 200:
        return f"Supabase answered HTTP {response.status_code}"
    return None
