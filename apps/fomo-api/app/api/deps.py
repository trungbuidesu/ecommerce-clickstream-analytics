"""FastAPI dependency injection."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from redis import Redis

from app.config import Settings, get_settings


def settings_dep() -> Settings:
    return get_settings()


def redis_dep(request: Request) -> Redis:
    return request.app.state.redis


SettingsDep = Annotated[Settings, Depends(settings_dep)]
RedisDep = Annotated[Redis, Depends(redis_dep)]
