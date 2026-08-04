# Layer 2 – Ingestion (Cửa ngõ tiếp nhận sự kiện)

**Phiên bản:** 1.0  
**Path code dự kiến:** `apps/ingestion-api`  
**Layer trước:** [Layer 1 – Data Collection](./layer-01-data-collection.md)  
**Layer sau:** [Layer 3 – Message Broker](./layer-03-message-broker.md)

---

## 1. Mục tiêu layer

Layer 2 nhận batch event qua HTTP, kiểm tra schema nhẹ (lightweight validation), chuẩn hóa (normalize) + bổ sung metadata, rồi produce vào Redpanda. API **stateless** (không lưu trạng thái) để scale ngang.

---

## 2. Phạm vi / Không thuộc phạm vi

**Thuộc phạm vi:**

- HTTP Ingestion API (FastAPI).
- Request validation & event normalization.
- Metadata enrichment (`ingest_timestamp`).
- Kafka-compatible producer → Redpanda.

**Không thuộc phạm vi:**

- Tính heatmap / active users / business aggregation.
- Query database nghiệp vụ hoặc lưu session dài hạn.
- Gọi AI/ML.
- Quản trị topic Redpanda (thuộc Layer 3 / infra).

---

## 3. Thành phần & công nghệ

| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Ingestion API | FastAPI | Nhận `POST /v1/events/batch` |
| Validation | Pydantic / schema check | Kiểm tra payload |
| Producer | aiokafka / confluent-kafka | Produce normalized events |
| Serialization | JSON | Đơn giản, dễ debug đồ án |

Cấu trúc thư mục gợi ý:

```text
apps/ingestion-api/
└── app/
    ├── api/           # routes
    ├── validation/
    ├── enrichment/
    └── producer/
```

---

## 4. Luồng dữ liệu trong layer

```text
Batch payload (N events) từ Layer 1
    ↓
Parse JSON
    ↓
Validate batch-level + từng event
    ↓
Enrich ingest_timestamp
    ↓
Flatten → N normalized events
    ↓
Produce → clickstream.raw-events  (invalid → clickstream.invalid-events)
    ↓
HTTP response nhanh cho client
```

---

## 5. Hợp đồng dữ liệu (input / output)

### 5.1. Endpoint

```http
POST /v1/events/batch
Content-Type: application/json
```

### 5.2. Input — batch từ client

Giống data contract Layer 1 (`schema_version`, `batch_id`, `session`, `page`, `events[]`).

Validate tối thiểu:

- `schema_version`, `batch_id`, `session.session_id`, mảng `events`
- `event_type` nằm trong whitelist
- `timestamp` hợp lệ
- `x_percent` / `y_percent` trong `0–100` nếu có tọa độ
- `max_events_per_batch = 100`, `max_request_body_size = 1MB`

### 5.3. Output — normalized event (flatten)

```json
{
  "schema_version": "1.0",
  "batch_id": "batch_01J4ABCD1234",
  "event_id": "evt_01J4E002",
  "event_type": "add_to_cart",
  "timestamp": 1715012345901,
  "ingest_timestamp": "2024-05-06T12:19:06.000Z",
  "session_id": "sess_9876abc123",
  "anonymous_user_id": "anon_456def",
  "page_url": "/products/iphone-15-pro",
  "page_type": "product_detail",
  "viewport_width": 1440,
  "viewport_height": 900,
  "x_percent": 72.4,
  "y_percent": 48.1,
  "track_id": "add-to-cart-button",
  "track_type": "primary-cta",
  "track_zone": "product-detail-right-panel",
  "metadata": {
    "product_id": "IP15P-256-BLK",
    "price": 999.0,
    "quantity": 1
  }
}
```

Partition key mặc định khi produce: `session_id` (giữ thứ tự trong session).

### 5.4. Response

Thành công:

```json
{
  "status": "accepted",
  "batch_id": "batch_01J4ABCD1234",
  "accepted_events": 24,
  "rejected_events": 0,
  "ingest_timestamp": "2024-05-06T12:19:06.000Z"
}
```

Lỗi schema:

```json
{
  "status": "rejected",
  "batch_id": "batch_01J4ABCD1234",
  "error_code": "INVALID_SCHEMA",
  "message": "events[3].event_type is required"
}
```

---

## 6. Cấu hình / thông số mặc định

```text
max_request_body_size = 1MB
max_events_per_batch = 100
request_timeout = 3s
producer_acks = 1
producer_linger_ms = 10
producer_batch_size = 32KB–64KB
```

Topic đích (chi tiết ở Layer 3):

- `clickstream.raw-events`
- `clickstream.invalid-events`

---

## 7. Tiêu chí hoàn thành (checklist)

- [ ] API nhận được batch từ web SDK.
- [ ] Validate schema; reject rõ ràng khi invalid.
- [ ] Flatten batch → normalized events có `ingest_timestamp`.
- [ ] Produce vào `clickstream.raw-events`; invalid vào topic riêng.
- [ ] API **stateless**; response nhanh; không business logic nặng.
- [ ] Mỗi event có `event_id`, `session_id`, `timestamp`, `ingest_timestamp` (ISO-8601).

---

## 8. Liên kết layer trước / sau

| Hướng | Layer | Ghi chú |
|---|---|---|
| Trước | [Layer 1](./layer-01-data-collection.md) | Batch JSON từ Tracking SDK |
| Sau | [Layer 3](./layer-03-message-broker.md) | Redpanda buffer |

Xem thêm: [layers/README.md](./README.md) · [system-overview.md](../system-overview.md)
