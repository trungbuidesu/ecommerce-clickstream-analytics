"""Reject path: schema batch-level invalid → 400."""

from fastapi.testclient import TestClient
from tests.conftest import MockProducer, sample_batch


def test_batch_reject_missing_session(
    client: TestClient, mock_producer: MockProducer
) -> None:
    bad = sample_batch()
    del bad["session"]
    response = client.post("/v1/events/batch", json=bad)
    assert response.status_code == 400
    body = response.json()
    assert body["status"] == "rejected"
    assert body["error_code"] == "INVALID_SCHEMA"
    assert body["batch_id"] == "batch-test-1"
    assert len(mock_producer.raw) == 0
    assert len(mock_producer.invalid) == 1


def test_batch_reject_unsupported_schema(client: TestClient) -> None:
    response = client.post("/v1/events/batch", json=sample_batch(schema_version="2.0"))
    assert response.status_code == 400
    assert response.json()["error_code"] == "INVALID_SCHEMA"


def test_batch_reject_empty_events(client: TestClient) -> None:
    response = client.post("/v1/events/batch", json=sample_batch(events=[]))
    assert response.status_code == 400
    assert response.json()["error_code"] == "INVALID_SCHEMA"


def test_batch_reject_too_many_events(client: TestClient) -> None:
    events = [
        {"event_id": f"e-{i}", "event_type": "page_view", "timestamp": i}
        for i in range(101)
    ]
    response = client.post("/v1/events/batch", json=sample_batch(events=events))
    assert response.status_code == 400
    assert response.json()["error_code"] == "INVALID_SCHEMA"
