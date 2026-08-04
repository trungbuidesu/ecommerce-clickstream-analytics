"""POST /v1/events/batch — validate, flatten, produce raw/invalid."""

from __future__ import annotations

import time
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError, field_validator

from app.api.deps import get_producer, settings_dep
from app.config import Settings
from app.enrichment.normalize import flatten_event, utc_now_iso
from app.logging_setup import get_logger
from app.producer.protocol import EventProducer
from app.validation.schemas import (
    BatchAccepted,
    BatchIn,
    BatchRejected,
    EventIn,
    PageInfo,
    SessionInfo,
)

router = APIRouter(prefix="/v1/events", tags=["events"])
logger = get_logger(__name__)


class BatchEnvelope(BaseModel):
    """Envelope batch: events còn raw để validate từng phần tử."""

    schema_version: str = Field(min_length=1)
    batch_id: str = Field(min_length=1)
    client_timestamp: int = Field(ge=0)
    session: SessionInfo
    page: PageInfo
    events: list[Any] = Field(min_length=1)

    @field_validator("schema_version")
    @classmethod
    def schema_version_supported(cls, value: str) -> str:
        """Chỉ chấp nhận schema_version 1.0."""
        if value != "1.0":
            raise ValueError("unsupported schema_version")
        return value


def _event_type_counts(events: list[EventIn]) -> dict[str, int]:
    """Đếm event_type để log (không dump payload)."""
    counts: dict[str, int] = {}
    for event in events:
        key = event.event_type.value
        counts[key] = counts.get(key, 0) + 1
    return counts


def _split_events(raw_events: list[Any]) -> tuple[list[EventIn], list[dict[str, Any]]]:
    """Tách event hợp lệ / không hợp lệ."""
    valid: list[EventIn] = []
    invalid: list[dict[str, Any]] = []
    for item in raw_events:
        try:
            valid.append(EventIn.model_validate(item))
        except ValidationError as exc:
            invalid.append(
                {
                    "raw": item if isinstance(item, dict) else {"value": item},
                    "errors": exc.errors(),
                }
            )
    return valid, invalid


@router.post("/batch")
async def post_events_batch(
    request: Request,
    settings: Annotated[Settings, Depends(settings_dep)],
    producer: Annotated[EventProducer, Depends(get_producer)],
) -> JSONResponse:
    """Nhận batch clickstream: validate → flatten → produce.

    Schema batch-level fail → 400 INVALID_SCHEMA.
    Event lẻ invalid → produce invalid; phần hợp lệ → raw; status accepted.
    """
    started = time.perf_counter()
    body_bytes = await request.body()
    if len(body_bytes) > settings.max_body_bytes:
        logger.warning(
            "batch_rejected",
            error_code="PAYLOAD_TOO_LARGE",
            body_bytes=len(body_bytes),
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        raise HTTPException(status_code=413, detail="payload too large")

    try:
        payload: Any = await request.json()
    except Exception:
        rejected = BatchRejected(message="invalid JSON body")
        logger.warning(
            "batch_rejected",
            error_code="INVALID_SCHEMA",
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        return JSONResponse(status_code=400, content=rejected.model_dump())

    if not isinstance(payload, dict):
        rejected = BatchRejected(message="body must be a JSON object")
        logger.warning(
            "batch_rejected",
            error_code="INVALID_SCHEMA",
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        return JSONResponse(status_code=400, content=rejected.model_dump())

    batch_id_hint = (
        payload.get("batch_id") if isinstance(payload.get("batch_id"), str) else None
    )

    try:
        envelope = BatchEnvelope.model_validate(payload)
    except ValidationError as exc:
        rejected = BatchRejected(
            message="batch schema validation failed",
            batch_id=batch_id_hint,
        )
        session_key = ""
        session = payload.get("session")
        if isinstance(session, dict) and isinstance(session.get("session_id"), str):
            session_key = session["session_id"]
        if batch_id_hint:
            try:
                await producer.produce_invalid(
                    session_key or batch_id_hint,
                    {
                        "batch_id": batch_id_hint,
                        "error_code": "INVALID_SCHEMA",
                        "errors": exc.errors(),
                    },
                )
            except Exception:
                logger.error(
                    "produce_invalid_failed", batch_id=batch_id_hint, exc_info=True
                )
        logger.warning(
            "batch_rejected",
            batch_id=batch_id_hint,
            error_code="INVALID_SCHEMA",
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        return JSONResponse(status_code=400, content=rejected.model_dump())

    if len(envelope.events) > settings.max_events_per_batch:
        rejected = BatchRejected(
            message=f"events exceed max {settings.max_events_per_batch}",
            batch_id=envelope.batch_id,
        )
        logger.warning(
            "batch_rejected",
            batch_id=envelope.batch_id,
            error_code="INVALID_SCHEMA",
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        return JSONResponse(status_code=400, content=rejected.model_dump())

    valid_events, invalid_items = _split_events(envelope.events)
    ingest_ts = utc_now_iso()
    accepted_count = 0
    rejected_count = len(invalid_items)
    session_id = envelope.session.session_id

    for item in invalid_items:
        try:
            await producer.produce_invalid(
                session_id,
                {
                    "batch_id": envelope.batch_id,
                    "error_code": "INVALID_EVENT",
                    "ingest_timestamp": ingest_ts,
                    **item,
                },
            )
        except Exception:
            logger.error(
                "produce_invalid_event_failed",
                batch_id=envelope.batch_id,
                exc_info=True,
            )

    if valid_events:
        batch = BatchIn(
            schema_version=envelope.schema_version,
            batch_id=envelope.batch_id,
            client_timestamp=envelope.client_timestamp,
            session=envelope.session,
            page=envelope.page,
            events=valid_events,
        )
        for event in valid_events:
            record = flatten_event(batch, event, ingest_ts)
            await producer.produce_raw(session_id, record)
            accepted_count += 1

    response = BatchAccepted(
        accepted_events=accepted_count,
        rejected_events=rejected_count,
        batch_id=envelope.batch_id,
        ingest_timestamp=ingest_ts,
    )
    logger.info(
        "batch_processed",
        batch_id=envelope.batch_id,
        accepted_events=accepted_count,
        rejected_events=rejected_count,
        event_type_counts=_event_type_counts(valid_events),
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
    )
    return JSONResponse(status_code=200, content=response.model_dump())
