"""FOMO API tests with mocked Redis."""

from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def redis_mock() -> MagicMock:
    return MagicMock()


@pytest.fixture
def client(redis_mock: MagicMock) -> Iterator[TestClient]:
    settings = Settings(
        app_name="fomo-api-test",
        log_level="WARNING",
        redis_host="localhost",
        redis_port=16379,
        cors_origins="http://localhost:5173",
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        app.state.redis = redis_mock
        yield test_client


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_active_users_hit(client: TestClient, redis_mock: MagicMock) -> None:
    redis_mock.get.return_value = "7"
    response = client.get("/v1/fomo/active-users", params={"page_type": "product_detail"})
    assert response.status_code == 200
    body = response.json()
    assert body["page_type"] == "product_detail"
    assert body["active_users"] == 7
    assert body["source"] == "redis"
    redis_mock.get.assert_called_once_with("page:product_detail:active_users")


def test_active_users_miss(client: TestClient, redis_mock: MagicMock) -> None:
    redis_mock.get.return_value = None
    response = client.get("/v1/fomo/active-users")
    assert response.status_code == 200
    assert response.json()["active_users"] == 0


def test_active_users_redis_error(client: TestClient, redis_mock: MagicMock) -> None:
    redis_mock.get.side_effect = ConnectionError("down")
    response = client.get("/v1/fomo/active-users", params={"page_type": "product_detail"})
    assert response.status_code == 200
    assert response.json()["active_users"] == 0
