"""GET /v1/fomo/active-users — read Redis hot path (graceful on miss/error)."""

from __future__ import annotations

import time

from fastapi import APIRouter, Query

from app.api.deps import RedisDep
from app.logging_setup import get_logger
from app.redis_client import active_users_key

logger = get_logger("fomo-api.fomo")

router = APIRouter(prefix="/v1/fomo", tags=["fomo"])


@router.get("/active-users")
def get_active_users(
    redis: RedisDep,
    page_type: str = Query(
        default="product_detail",
        min_length=1,
        max_length=64,
        description="L5 page_type segment in Redis key",
    ),
) -> dict[str, object]:
    """Return approx active users for page_type from Redis.

    Miss or Redis errors → active_users=0 (do not fail the shop UX).
    """
    started = time.perf_counter()
    key = active_users_key(page_type)
    hit = False
    active_users = 0
    error: str | None = None

    try:
        raw = redis.get(key)
        if raw is not None:
            hit = True
            try:
                active_users = int(raw)
            except (TypeError, ValueError):
                active_users = 0
                error = "invalid_value"
    except Exception as exc:
        error = type(exc).__name__
        logger.warning(
            "redis_read_fail",
            page_type=page_type,
            key=key,
            error=error,
        )

    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    logger.info(
        "fomo_active_users",
        path="/v1/fomo/active-users",
        page_type=page_type,
        key=key,
        hit=hit,
        active_users=active_users,
        latency_ms=latency_ms,
        error=error,
    )
    return {
        "page_type": page_type,
        "active_users": active_users,
        "source": "redis",
    }
