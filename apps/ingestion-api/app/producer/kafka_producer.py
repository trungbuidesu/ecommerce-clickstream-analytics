"""Wrapper aiokafka produce sang Redpanda (raw / invalid topics)."""

from __future__ import annotations

import json
from typing import Any

from aiokafka import AIOKafkaProducer

from app.config import Settings
from app.logging_setup import get_logger

logger = get_logger(__name__)


class KafkaEventProducer:
    """Producer async: partition key = session_id; value = JSON UTF-8."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._producer: AIOKafkaProducer | None = None

    async def start(self) -> None:
        """Khởi tạo AIOKafkaProducer và kết nối bootstrap servers."""
        self._producer = AIOKafkaProducer(
            bootstrap_servers=self._settings.redpanda_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8") if k else None,
            acks="all",
        )
        await self._producer.start()
        logger.info(
            "kafka_producer_started",
            bootstrap=self._settings.redpanda_bootstrap_servers,
            topic_raw=self._settings.topic_raw_events,
            topic_invalid=self._settings.topic_invalid_events,
        )

    async def stop(self) -> None:
        """Flush và đóng producer."""
        if self._producer is not None:
            await self._producer.stop()
            self._producer = None
            logger.info("kafka_producer_stopped")

    async def produce_raw(self, key: str, value: dict[str, Any]) -> None:
        """Produce event hợp lệ vào clickstream.raw-events."""
        await self._send(self._settings.topic_raw_events, key, value)

    async def produce_invalid(self, key: str, value: dict[str, Any]) -> None:
        """Produce bản ghi lỗi vào clickstream.invalid-events."""
        await self._send(self._settings.topic_invalid_events, key, value)

    async def _send(self, topic: str, key: str, value: dict[str, Any]) -> None:
        if self._producer is None:
            raise RuntimeError("producer_not_started")
        try:
            await self._producer.send_and_wait(topic, value=value, key=key)
            logger.info("produce_ok", topic=topic, session_id=key)
        except Exception:
            logger.error("produce_fail", topic=topic, session_id=key, exc_info=True)
            raise


class NoOpEventProducer:
    """Producer no-op khi kafka_enabled=false (dev/test không cần broker)."""

    async def start(self) -> None:
        """Không kết nối broker."""
        logger.info("noop_producer_started")

    async def stop(self) -> None:
        """Không làm gì."""
        logger.info("noop_producer_stopped")

    async def produce_raw(self, key: str, value: dict[str, Any]) -> None:
        """Bỏ qua produce raw."""
        logger.info(
            "noop_produce_raw", session_id=key, event_type=value.get("event_type")
        )

    async def produce_invalid(self, key: str, value: dict[str, Any]) -> None:
        """Bỏ qua produce invalid."""
        logger.info("noop_produce_invalid", session_id=key)
