"""Builds the FastAPI app."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.supabase_client import SupabaseFactory, check_connection, make_factory

logger = logging.getLogger("uvicorn.error")


def create_app(supabase_factory: SupabaseFactory | None = None, check_supabase: bool = True) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if supabase_factory is not None:
            app.state.supabase_factory = supabase_factory
        else:
            settings = get_settings()
            app.state.supabase_factory = make_factory(settings.supabase_url, settings.supabase_key)
            if check_supabase:
                problem = check_connection(settings.supabase_url, settings.supabase_key)
                if problem is None:
                    logger.info("Server running and connected to Supabase")
                else:
                    logger.warning(
                        "Server running, but Supabase could not be reached (%s). "
                        "Check SUPABASE_URL and SUPABASE_KEY in .env.",
                        problem,
                    )
        yield

    return FastAPI(
        title="Supabase Auth API",
        description="Sign up, log in, log out and protected routes, with Supabase as the identity provider.",
        version="1.0.0",
        lifespan=lifespan,
    )


app = create_app()
