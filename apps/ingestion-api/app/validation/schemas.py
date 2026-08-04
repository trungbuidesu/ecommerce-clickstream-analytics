"""Schemas Pydantic khớp hợp đồng Layer 1 (`EventBatch`)."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class EventType(StrEnum):
    """Whitelist event_type từ Tracking SDK."""

    PAGE_VIEW = "page_view"
    MOUSE_MOVE = "mouse_move"
    CLICK = "click"
    PRODUCT_IMPRESSION = "product_impression"
    PRODUCT_VIEW = "product_view"
    ADD_TO_CART = "add_to_cart"
    REMOVE_FROM_CART = "remove_from_cart"
    CHECKOUT_START = "checkout_start"
    CHECKOUT_SUBMIT = "checkout_submit"
    SCROLL_DEPTH = "scroll_depth"
    PRODUCT_CARD_HOVER = "product_card_hover"
    IMAGE_HOVER = "image_hover"


class SessionInfo(BaseModel):
    """Thông tin session gắn vào mọi batch."""

    session_id: str = Field(min_length=1)
    anonymous_user_id: str = Field(min_length=1)
    user_id_hash: str | None = None
    user_agent: str | None = None
    device_type: Literal["desktop", "mobile", "tablet"]
    viewport_width: int = Field(ge=0)
    viewport_height: int = Field(ge=0)


class PageInfo(BaseModel):
    """Ngữ cảnh trang tại thời điểm flush."""

    page_url: str = Field(min_length=1)
    page_type: str = Field(min_length=1)
    referrer: str = ""


class EventIn(BaseModel):
    """Một sự kiện trong batch (trước flatten)."""

    event_id: str = Field(min_length=1)
    event_type: EventType
    timestamp: int = Field(ge=0)
    x_percent: float | None = Field(default=None, ge=0, le=100)
    y_percent: float | None = Field(default=None, ge=0, le=100)
    track_id: str | None = None
    track_type: str | None = None
    track_zone: str | None = None
    metadata: dict[str, Any] | None = None


class BatchIn(BaseModel):
    """Payload POST `/v1/events/batch` từ web SDK."""

    schema_version: str = Field(min_length=1)
    batch_id: str = Field(min_length=1)
    client_timestamp: int = Field(ge=0)
    session: SessionInfo
    page: PageInfo
    events: list[EventIn] = Field(min_length=1)

    @field_validator("schema_version")
    @classmethod
    def schema_version_supported(cls, value: str) -> str:
        """Chỉ chấp nhận schema_version 1.0 ở đợt này."""
        if value != "1.0":
            raise ValueError("unsupported schema_version")
        return value


class BatchAccepted(BaseModel):
    """Response khi batch được xử lý (có thể có rejected_events lẻ)."""

    status: Literal["accepted"] = "accepted"
    accepted_events: int
    rejected_events: int
    batch_id: str
    ingest_timestamp: str


class BatchRejected(BaseModel):
    """Response khi schema batch-level không hợp lệ."""

    status: Literal["rejected"] = "rejected"
    error_code: Literal["INVALID_SCHEMA"] = "INVALID_SCHEMA"
    message: str
    batch_id: str | None = None
