"""Fixtures: mock producer + TestClient app (không cần Redpanda)."""

from __future__ import annotations

from typing import Any

import pytest
from app.config import Settings
from app.main import create_app
from fastapi.testclient import TestClient


class MockProducer:
    """Producer ghi nhớ message để assert trong test."""

    def __init__(self) -> None:
        self.raw: list[tuple[str, dict[str, Any]]] = []
        self.invalid: list[tuple[str, dict[str, Any]]] = []
        self.started = False
        self.stopped = False

    async def start(self) -> None:
        self.started = True

    async def stop(self) -> None:
        self.stopped = True

    async def produce_raw(self, key: str, value: dict[str, Any]) -> None:
        self.raw.append((key, value))

    async def produce_invalid(self, key: str, value: dict[str, Any]) -> None:
        self.invalid.append((key, value))


def sample_batch(**overrides: Any) -> dict[str, Any]:
    """Payload batch tối thiểu hợp lệ."""
    batch: dict[str, Any] = {
        "schema_version": "1.0",
        "batch_id": "batch-test-1",
        "client_timestamp": 1_700_000_000_000,
        "session": {
            "session_id": "sess-1",
            "anonymous_user_id": "anon-1",
            "device_type": "desktop",
            "viewport_width": 1280,
            "viewport_height": 720,
        },
        "page": {
            "page_url": "http://localhost:5173/",
            "page_type": "home",
            "referrer": "",
        },
        "events": [
            {
                "event_id": "evt-1",
                "event_type": "page_view",
                "timestamp": 1_700_000_000_000,
            }
        ],
    }
    batch.update(overrides)
    return batch


@pytest.fixture
def mock_producer() -> MockProducer:
    """Mock EventProducer."""
    return MockProducer()


@pytest.fixture
def client(mock_producer: MockProducer) -> TestClient:
    """HTTP client với Kafka tắt / producer mock."""
    settings = Settings(kafka_enabled=False, log_level="WARNING")
    app = create_app(settings=settings, producer=mock_producer)
    with TestClient(app) as test_client:
        yield test_client
