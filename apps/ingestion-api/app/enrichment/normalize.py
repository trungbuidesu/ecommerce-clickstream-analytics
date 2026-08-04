"""Flatten batch → bản ghi phẳng + gắn `ingest_timestamp`."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.validation.schemas import BatchIn, EventIn


def utc_now_iso() -> str:
    """Timestamp UTC ISO-8601 dùng làm ingest_timestamp."""
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def flatten_event(
    batch: BatchIn,
    event: EventIn,
    ingest_timestamp: str,
) -> dict[str, Any]:
    """Gộp session/page/event thành một document phẳng cho topic raw.

    Giữ metadata gốc; không log/ghi PII ngoài các field đã có trong contract.
    """
    flattened: dict[str, Any] = {
        "schema_version": batch.schema_version,
        "batch_id": batch.batch_id,
        "client_timestamp": batch.client_timestamp,
        "ingest_timestamp": ingest_timestamp,
        "session_id": batch.session.session_id,
        "anonymous_user_id": batch.session.anonymous_user_id,
        "user_id_hash": batch.session.user_id_hash,
        "user_agent": batch.session.user_agent,
        "device_type": batch.session.device_type,
        "viewport_width": batch.session.viewport_width,
        "viewport_height": batch.session.viewport_height,
        "page_url": batch.page.page_url,
        "page_type": batch.page.page_type,
        "referrer": batch.page.referrer,
        "event_id": event.event_id,
        "event_type": event.event_type.value,
        "timestamp": event.timestamp,
        "x_percent": event.x_percent,
        "y_percent": event.y_percent,
        "track_id": event.track_id,
        "track_type": event.track_type,
        "track_zone": event.track_zone,
        "metadata": event.metadata,
    }
    return flattened


def flatten_batch(
    batch: BatchIn, ingest_timestamp: str | None = None
) -> list[dict[str, Any]]:
    """Flatten toàn bộ events trong batch với cùng ingest_timestamp."""
    stamp = ingest_timestamp or utc_now_iso()
    return [flatten_event(batch, event, stamp) for event in batch.events]
