"""Smoke consume Layer 3: đọc N message từ topic, log structlog (không dump PII).

Chạy từ apps/ingestion-api (tái dùng aiokafka + structlog):

  uv run python ../../infra/redpanda/smoke_consume.py

Env:
  REDPANDA_BOOTSTRAP_SERVERS  (mặc định localhost:19092)
  SMOKE_TOPIC                 (mặc định clickstream.raw-events)
  SMOKE_MAX_MESSAGES          (mặc định 5)
  SMOKE_TIMEOUT_SEC           (mặc định 15)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import uuid
from typing import Any

import structlog
from aiokafka import AIOKafkaConsumer


def configure_logging() -> None:
    """Cấu hình structlog JSON cho smoke (không dump payload)."""
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(20),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )


def event_type_from_value(raw: bytes | None) -> str | None:
    """Lấy event_type nếu value là JSON hợp lệ; bỏ qua lỗi parse."""
    if not raw:
        return None
    try:
        payload: Any = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if isinstance(payload, dict):
        value = payload.get("event_type")
        return value if isinstance(value, str) else None
    return None


async def smoke_consume(
    bootstrap: str,
    topic: str,
    max_messages: int,
    timeout_sec: float,
) -> int:
    """Consume tối đa max_messages hoặc hết timeout; trả số message đã đọc.

    Partition key kỳ vọng = session_id (L2 producer). Chỉ log metadata.
    """
    log = structlog.get_logger("l3-smoke")
    group_id = f"l3-smoke-{uuid.uuid4().hex[:8]}"
    started = time.perf_counter()
    consumed = 0

    log.info(
        "smoke_consume_start",
        bootstrap=bootstrap,
        topic=topic,
        group_id=group_id,
        max_messages=max_messages,
        timeout_sec=timeout_sec,
    )

    consumer = AIOKafkaConsumer(
        topic,
        bootstrap_servers=bootstrap,
        group_id=group_id,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
    )

    try:
        await consumer.start()
        deadline = time.monotonic() + timeout_sec
        while consumed < max_messages and time.monotonic() < deadline:
            batch = await consumer.getmany(timeout_ms=1000, max_records=max_messages)
            if not batch:
                continue
            for tp, records in batch.items():
                for record in records:
                    session_id = record.key.decode("utf-8") if record.key else None
                    log.info(
                        "smoke_message",
                        topic=record.topic,
                        partition=record.partition,
                        offset=record.offset,
                        session_id=session_id,
                        event_type=event_type_from_value(record.value),
                    )
                    consumed += 1
                    if consumed >= max_messages:
                        break
                if consumed >= max_messages:
                    break
    except Exception:
        log.error(
            "smoke_consume_fail",
            bootstrap=bootstrap,
            topic=topic,
            consumed=consumed,
            duration_ms=round((time.perf_counter() - started) * 1000, 2),
            exc_info=True,
        )
        raise
    finally:
        await consumer.stop()

    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    ok = consumed > 0
    log.info(
        "smoke_consume_done",
        bootstrap=bootstrap,
        topic=topic,
        consumed=consumed,
        duration_ms=duration_ms,
        success=ok,
    )
    return consumed


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI / env cho smoke consume."""
    parser = argparse.ArgumentParser(
        description="Layer 3 smoke consume (structlog, no PII dump)"
    )
    parser.add_argument(
        "--bootstrap",
        default=os.getenv("REDPANDA_BOOTSTRAP_SERVERS", "localhost:19092"),
        help="Kafka bootstrap servers",
    )
    parser.add_argument(
        "--topic",
        default=os.getenv("SMOKE_TOPIC", "clickstream.raw-events"),
        help="Topic to consume",
    )
    parser.add_argument(
        "--max-messages",
        type=int,
        default=int(os.getenv("SMOKE_MAX_MESSAGES", "5")),
        help="Stop after N messages",
    )
    parser.add_argument(
        "--timeout-sec",
        type=float,
        default=float(os.getenv("SMOKE_TIMEOUT_SEC", "15")),
        help="Overall consume timeout seconds",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point CLI: 0 nếu đọc được ≥1 message, 1 nếu không / lỗi."""
    configure_logging()
    args = parse_args(argv)
    try:
        consumed = asyncio.run(
            smoke_consume(
                bootstrap=args.bootstrap,
                topic=args.topic,
                max_messages=args.max_messages,
                timeout_sec=args.timeout_sec,
            )
        )
    except Exception:
        return 1
    return 0 if consumed > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
