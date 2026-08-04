# Layer 4 – Stream Processing (Xử lý luồng)

**Phiên bản:** 1.0  
**Path code dự kiến:** `apps/spark-jobs`  
**Layer trước:** [Layer 3 – Message Broker](./layer-03-message-broker.md)  
**Layer sau:** [Layer 5 – Storage Tiering](./layer-05-storage-tiering.md)

---

## 1. Mục tiêu layer

Layer 4 dùng **Apache Spark Structured Streaming** để consume event từ Redpanda, xử lý trên RAM theo micro-batch / streaming, rồi **routing** (phân luồng) kết quả sang Hot Path và Cold Path ở Layer 5.

Ba nhiệm vụ cốt lõi:

1. **Windowing & Binning** — gom tọa độ theo lưới (ví dụ ô 10×10) và cửa sổ thời gian (ví dụ 5 giây) để tính mật độ chuột.
2. **Filtering / Masking** — lọc event rác hoặc vùng nhạy cảm còn sót.
3. **Data Routing** — đẩy aggregation → Redis; tọa độ/time-series → InfluxDB; raw/aggregated columnar → MinIO Parquet.

---

## 2. Phạm vi / Không thuộc phạm vi

**Thuộc phạm vi:**

- Spark jobs streaming (và batch ad-hoc nếu cần).
- Aggregation phục vụ FOMO / heatmap.
- Ghi kết quả vào các sink Layer 5.

**Không thuộc phạm vi:**

- UI FOMO / Grafana dashboard (Layer 6).
- Quản trị broker (Layer 3).
- Tracking phía browser (Layer 1).

---

## 3. Thành phần & công nghệ

| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Compute | Apache Spark Structured Streaming | Xử lý luồng |
| Source | Redpanda (Kafka source) | Đọc `clickstream.raw-events` |
| Sinks | Redis, InfluxDB, MinIO | Hot / Cold path |

Cấu trúc gợi ý:

```text
apps/spark-jobs/
├── streaming/     # job realtime
└── batch/         # job ad-hoc / backfill
```

---

## 4. Luồng dữ liệu trong layer

```text
Consume clickstream.raw-events
    ↓
Parse / validate nhẹ lại schema_version
    ↓
Filter noise / mask sensitive zones
    ↓
Window + bin (heatmap density, active users, …)
    ↓
Route:
  4a Hot aggregation  → Redis
  4b Hot coordinates  → InfluxDB
  4c Cold columnar    → MinIO (Parquet)
```

---

## 5. Hợp đồng dữ liệu (input / output)

**Input:** normalized event từ Layer 2/3 (JSON).

**Output (ví dụ định hướng — chi tiết schema chốt khi implement):**

| Sink | Dạng dữ liệu | Ví dụ dùng |
|---|---|---|
| Redis | Key-value / counters | `page:{id}:active_users = 120` |
| InfluxDB | Time-series points | `(page_url, bin_x, bin_y, count, time)` |
| MinIO | Parquet files | Raw + aggregated events dài hạn |

---

## 6. Cấu hình / thông số mặc định (định hướng)

```text
heatmap_bin_size ≈ 10x10 (logical grid trên viewport %)
window_duration ≈ 5s
checkpoint_location = (bắt buộc cho streaming reliability)
```

Thông số chính xác sẽ được chốt khi scaffold Spark jobs — không bịa endpoint/API chưa có.

---

## 7. Tiêu chí hoàn thành (checklist)

- [ ] Job Spark đọc được topic `clickstream.raw-events`.
- [ ] Có windowing + binning cho mật độ chuột.
- [ ] Có filtering/masking cơ bản.
- [ ] Routing đủ 3 nhánh: Redis, InfluxDB, MinIO.
- [ ] Checkpoint / fault tolerance cấu hình được cho demo.

---

## 8. Liên kết layer trước / sau

| Hướng | Layer | Ghi chú |
|---|---|---|
| Trước | [Layer 3](./layer-03-message-broker.md) | Source events |
| Sau | [Layer 5](./layer-05-storage-tiering.md) | Storage sinks |

Xem thêm: [layers/README.md](./README.md) · [system-overview.md](../system-overview.md)
