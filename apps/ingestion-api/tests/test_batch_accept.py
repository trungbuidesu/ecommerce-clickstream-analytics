"""Accept path: validate → flatten → produce raw."""

from fastapi.testclient import TestClient
from tests.conftest import MockProducer, sample_batch


def test_batch_accept_produces_raw(
    client: TestClient, mock_producer: MockProducer
) -> None:
    response = client.post("/v1/events/batch", json=sample_batch())
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "accepted"
    assert body["accepted_events"] == 1
    assert body["rejected_events"] == 0
    assert body["batch_id"] == "batch-test-1"
    assert "ingest_timestamp" in body
    assert len(mock_producer.raw) == 1
    key, value = mock_producer.raw[0]
    assert key == "sess-1"
    assert value["event_type"] == "page_view"
    assert value["session_id"] == "sess-1"
    assert value["ingest_timestamp"] == body["ingest_timestamp"]
    assert value["batch_id"] == "batch-test-1"


def test_partial_invalid_event(
    client: TestClient,
    mock_producer: MockProducer,
) -> None:
    batch = sample_batch(
        events=[
            {
                "event_id": "evt-ok",
                "event_type": "click",
                "timestamp": 1,
            },
            {
                "event_id": "evt-bad",
                "event_type": "not_a_real_type",
                "timestamp": 2,
            },
        ]
    )
    response = client.post("/v1/events/batch", json=batch)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "accepted"
    assert body["accepted_events"] == 1
    assert body["rejected_events"] == 1
    assert len(mock_producer.raw) == 1
    assert len(mock_producer.invalid) == 1
    assert mock_producer.invalid[0][1]["error_code"] == "INVALID_EVENT"
