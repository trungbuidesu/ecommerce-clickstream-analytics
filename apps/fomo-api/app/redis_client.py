"""Redis client helpers for FOMO active-users reads."""

from __future__ import annotations

from redis import Redis

from app.config import Settings


def build_redis(settings: Settings) -> Redis:
    """Create a sync Redis client (decode strings)."""
    return Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        decode_responses=True,
        socket_connect_timeout=settings.redis_socket_timeout,
        socket_timeout=settings.redis_socket_timeout,
    )


def active_users_key(page_type: str) -> str:
    """L5 contract: page:{page_type}:active_users."""
    return f"page:{page_type}:active_users"
