"""Dependency injection helpers cho FastAPI routes."""

from __future__ import annotations

from fastapi import Request

from app.config import Settings
from app.producer.protocol import EventProducer


def get_producer(request: Request) -> EventProducer:
    """Lấy EventProducer gắn trên app.state (khởi tạo trong lifespan)."""
    return request.app.state.producer


def settings_dep(request: Request) -> Settings:
    """Inject Settings gắn trên app.state (test có thể override)."""
    return request.app.state.settings
