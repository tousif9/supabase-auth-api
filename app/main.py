"""Builds the FastAPI app."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.docs import use_custom_openapi
from app.errors import register_error_handlers
from app.rate_limit import LoginLimiter
from app.routes import auth, protected, public
from app.supabase_client import SupabaseFactory, check_connection, make_factory

logger = logging.getLogger("uvicorn.error")


def create_app(
    supabase_factory: SupabaseFactory | None = None,
    check_supabase: bool = True,
    login_limiter: LoginLimiter | None = None,
) -> FastAPI:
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

    app = FastAPI(
        title="Supabase Auth API",
        description="Sign up, log in, log out and protected routes, with Supabase as the identity provider.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.login_limiter = login_limiter or LoginLimiter()
    register_error_handlers(app)
    app.include_router(auth.router)
    app.include_router(public.router)
    app.include_router(protected.router)
    use_custom_openapi(app)
    return app


app = create_app()
