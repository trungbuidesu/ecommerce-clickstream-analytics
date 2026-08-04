# Layer 3 – Message Broker (Buffer & Decoupling)

**Phiên bản:** 1.0  
**Path code dự kiến:** `infra/redpanda`, cấu hình trong `docker-compose.yml`  
**Layer trước:** [Layer 2 – Ingestion](./layer-02-ingestion.md)  
**Layer sau:** [Layer 4 – Stream Processing](./layer-04-stream-processing.md)

---

## 1. Mục tiêu layer

Layer 3 dùng Redpanda (Kafka-compatible) làm **message broker** để:

- Hấp thụ traffic spike (ví dụ Flash Sale) — tránh bottleneck (thắt cổ chai) đập thẳng vào Spark.
- **Decouple** (tách rời) Ingestion API khỏi Stream Processing.
- Giữ event an toàn trong retention window để consumer đọc lại khi cần.

---

## 2. Phạm vi / Không thuộc phạm vi

**Thuộc phạm vi:**

- Triển khai / cấu hình Redpanda (local via Docker).
- Topic design, partition, retention.
- Đảm bảo producer (L2) và consumer (L4) dùng cùng contract.

**Không thuộc phạm vi:**

- Validate business payload (đã làm ở L2).
- Windowing / aggregation (L4).
- Lưu trữ dài hạn Parquet (L5 Cold Path).

---

## 3. Thành phần & công nghệ

| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Broker | Redpanda | Kafka-compatible, nhẹ cho đồ án |
| Topics | `clickstream.*` | Phân kênh raw / invalid (và mở rộng sau) |
| Infra | Docker Compose + `infra/redpanda` | Chạy local / demo |

---

## 4. Luồng dữ liệu trong layer

```text
Layer 2 Producer
    ↓ produce (key = session_id)
Topic clickstream.raw-events  (hoặc invalid-events)
    ↓
Layer 4 Spark consumer (micro-batch / streaming)
```

Broker chỉ **buffer & fan-out**; không biến đổi nghiệp vụ.

---

## 5. Hợp đồng dữ liệu (input / output)

### 5.1. Topics

| Topic | Vai trò |
|---|---|
| `clickstream.raw-events` | Normalized events hợp lệ từ Ingestion |
| `clickstream.invalid-events` | Event lỗi schema / không xử lý được |

Có thể mở rộng sau (ví dụ tách theo loại event) nhưng mặc định đồ án giữ 2 topic trên cho đơn giản.

### 5.2. Partition key

- **Mặc định:** `session_id` — giữ thứ tự event trong session, phân tán tải theo nhiều session.
- **Thay thế (heatmap theo page):** `page_url` — khi ưu tiên gom theo trang.

### 5.3. Message

- **Key:** `session_id` (hoặc object chứa `session_id`).
- **Value:** normalized JSON event (xem Layer 2).

---

## 6. Cấu hình / thông số mặc định (demo)

```text
topic: clickstream.raw-events
partitions: 6–12
replication_factor: 1
retention: 24h–72h  (môi trường demo)
```

---

## 7. Tiêu chí hoàn thành (checklist)

- [ ] Redpanda chạy được qua Docker Compose.
- [ ] Topic `clickstream.raw-events` và `clickstream.invalid-events` tồn tại.
- [ ] Layer 2 produce thành công; có thể consume thử (CLI / console).
- [ ] Partition key theo `session_id` được áp dụng.
- [ ] Retention phù hợp môi trường demo.

---

## 8. Liên kết layer trước / sau

| Hướng | Layer | Ghi chú |
|---|---|---|
| Trước | [Layer 2](./layer-02-ingestion.md) | Producer |
| Sau | [Layer 4](./layer-04-stream-processing.md) | Consumer Spark |

Xem thêm: [layers/README.md](./README.md) · [system-overview.md](../system-overview.md)
