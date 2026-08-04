"""App factory FastAPI: CORS, lifespan producer, routes."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_events import router as events_router
from app.api.routes_health import router as health_router
from app.config import Settings, get_settings
from app.logging_setup import configure_logging, get_logger
from app.producer.kafka_producer import KafkaEventProducer, NoOpEventProducer
from app.producer.protocol import EventProducer

logger = get_logger(__name__)


def build_producer(settings: Settings) -> EventProducer:
    """Chọn Kafka thật hoặc no-op theo `kafka_enabled`."""
    if settings.kafka_enabled:
        return KafkaEventProducer(settings)
    return NoOpEventProducer()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Start/stop producer gắn trên app.state."""
    settings: Settings = app.state.settings
    producer: EventProducer = app.state.producer
    await producer.start()
    logger.info("app_started", app_name=settings.app_name)
    try:
        yield
    finally:
        await producer.stop()
        logger.info("app_stopped")


def create_app(
    settings: Settings | None = None, producer: EventProducer | None = None
) -> FastAPI:
    """Tạo FastAPI app — cho phép inject settings/producer trong test."""
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)

    app = FastAPI(title=resolved.app_name, version="0.1.0", lifespan=lifespan)
    app.state.settings = resolved
    app.state.producer = producer or build_producer(resolved)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_origin_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(events_router)
    return app


app = create_app()
