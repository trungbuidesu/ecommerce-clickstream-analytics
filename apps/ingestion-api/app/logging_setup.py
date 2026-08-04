"""Cấu hình structlog JSON — không ghi PII / payload batch đầy đủ."""

from __future__ import annotations

import logging
import sys

import structlog


def configure_logging(log_level: str = "INFO") -> None:
    """Khởi tạo structured logging cho toàn process.

    Chỉ log metadata vận hành (batch_id, counters, latency, error_code).
    Không dump nội dung form / raw event payload.
    """
    level = getattr(logging, log_level.upper(), logging.INFO)

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = "ingestion-api") -> structlog.typing.FilteringBoundLogger:
    """Lấy logger gắn tên module/request handler."""
    return structlog.get_logger(name)
