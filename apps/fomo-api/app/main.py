"""App factory FastAPI: CORS, Redis client, routes."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis import Redis

from app.api.routes_fomo import router as fomo_router
from app.api.routes_health import router as health_router
from app.config import Settings, get_settings
from app.logging_setup import configure_logging, get_logger
from app.redis_client import build_redis

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Attach Redis client; close on shutdown."""
    settings: Settings = app.state.settings
    redis: Redis = build_redis(settings)
    app.state.redis = redis
    logger.info(
        "app_started",
        app_name=settings.app_name,
        redis_host=settings.redis_host,
        redis_port=settings.redis_port,
    )
    try:
        yield
    finally:
        redis.close()
        logger.info("app_stopped")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Tạo FastAPI app — cho phép inject settings trong test."""
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)

    app = FastAPI(title=resolved.app_name, version="0.1.0", lifespan=lifespan)
    app.state.settings = resolved

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_origin_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(fomo_router)
    return app


app = create_app()
