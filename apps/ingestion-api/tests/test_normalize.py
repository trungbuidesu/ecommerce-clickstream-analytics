"""Unit tests flatten + ingest_timestamp."""

from app.enrichment.normalize import flatten_batch, flatten_event, utc_now_iso
from app.validation.schemas import BatchIn, EventIn, EventType, PageInfo, SessionInfo


def _batch() -> BatchIn:
    return BatchIn(
        schema_version="1.0",
        batch_id="b1",
        client_timestamp=100,
        session=SessionInfo(
            session_id="s1",
            anonymous_user_id="a1",
            device_type="desktop",
            viewport_width=800,
            viewport_height=600,
        ),
        page=PageInfo(page_url="http://x/", page_type="home", referrer=""),
        events=[
            EventIn(event_id="e1", event_type=EventType.PAGE_VIEW, timestamp=100),
            EventIn(
                event_id="e2",
                event_type=EventType.CLICK,
                timestamp=101,
                x_percent=10.5,
                y_percent=20.0,
                track_id="btn-1",
            ),
        ],
    )


def test_utc_now_iso_suffix() -> None:
    stamp = utc_now_iso()
    assert stamp.endswith("Z")


def test_flatten_event_fields() -> None:
    batch = _batch()
    stamp = "2026-01-01T00:00:00Z"
    record = flatten_event(batch, batch.events[0], stamp)
    assert record["ingest_timestamp"] == stamp
    assert record["session_id"] == "s1"
    assert record["page_type"] == "home"
    assert record["event_type"] == "page_view"
    assert record["event_id"] == "e1"


def test_flatten_batch_same_stamp() -> None:
    records = flatten_batch(_batch(), ingest_timestamp="2026-01-01T00:00:00Z")
    assert len(records) == 2
    assert records[0]["ingest_timestamp"] == records[1]["ingest_timestamp"]
    assert records[1]["event_type"] == "click"
    assert records[1]["x_percent"] == 10.5
