# Layer 5 – Storage Tiering (Phân tầng lưu trữ)

**Phiên bản:** 1.0  
**Path code dự kiến:** `infra/redis`, `infra/influxdb`, `infra/minio`  
**Layer trước:** [Layer 4 – Stream Processing](./layer-04-stream-processing.md)  
**Layer sau:** [Layer 6 – Business Value](./layer-06-business-value.md)

---

## 1. Mục tiêu layer

Layer 5 lưu kết quả đã xử lý theo **hai đường**:

| Path | Store | Mục tiêu |
|---|---|---|
| **Hot Path** | Redis | Trạng thái tức thời, latency thấp (FOMO) |
| **Hot Path** | InfluxDB | Time-series không gian-thời gian (heatmap gần realtime) |
| **Cold Path** | MinIO + Parquet | Lưu dài hạn, nén columnar phục vụ AI/ML / ad-hoc analytics |

---

## 2. Phạm vi / Không thuộc phạm vi

**Thuộc phạm vi:**

- Triển khai và cấu hình Redis, InfluxDB, MinIO.
- Quy ước key / measurement / bucket path.
- Retention & dung lượng phù hợp demo.

**Không thuộc phạm vi:**

- Logic aggregation (thuộc Layer 4).
- UI query / dashboard (thuộc Layer 6).
- Training model ML chi tiết.

---

## 3. Thành phần & công nghệ

| Store | Loại | Vai trò |
|---|---|---|
| Redis | In-memory cache / KV | Active users, counters realtime |
| InfluxDB | Time-series DB | Tọa độ / bin density theo thời gian |
| MinIO | S3-compatible object storage | Parquet raw + aggregated |

---

## 4. Luồng dữ liệu trong layer

```text
Layer 4 Spark sinks
    ├─→ Redis     (hot aggregation)
    ├─→ InfluxDB  (hot coordinates / bins)
    └─→ MinIO     (cold Parquet)
         ↓
Layer 6 consumers (FOMO API, Grafana, ML jobs)
```

---

## 5. Hợp đồng dữ liệu (input / output)

**Input:** kết quả từ Spark (đã aggregate hoặc event đã filter).

**Output / access pattern:**

| Store | Pattern đọc | Consumer điển hình |
|---|---|---|
| Redis | `GET` / scan key theo page | FOMO badge (`latency < 10ms` mục tiêu) |
| InfluxDB | Flux / SQL | Grafana heatmap |
| MinIO | List + read Parquet | Batch ML / notebook |

Ví dụ Redis (chốt demo):

```text
page:product_detail:active_users = 120
```

TTL **120s**. Key theo **`page_type`**, không theo product_id/SKU.

Ví dụ MinIO path (chốt demo):

```text
s3://clickstream/raw/dt=YYYY-MM-DD/hour=HH/*.parquet
s3://clickstream/agg/dt=YYYY-MM-DD/hour=HH/*.parquet
```

---

## 6. Cấu hình / thông số mặc định (demo)

- Redis: TTL **120s** cho `page:{page_type}:active_users`.
- InfluxDB: measurement `heatmap_bins`; bucket retention **7d** (áp dụng lúc volume init lần đầu).
- MinIO: Parquet Snappy; prefixes `raw/` + `agg/` dưới bucket `clickstream`.

---

## 7. Tiêu chí hoàn thành (checklist)

Checklist vận hành / implement: [`logs/layers/layer-05-storage-tiering.checklist.md`](../logs/layers/layer-05-storage-tiering.checklist.md) (đã done). Tóm tắt:

- Redis, InfluxDB, MinIO qua Docker Compose.
- Spark ghi cả 3 sink.
- Quy ước key / measurement / prefix ghi tại `infra/*/README.md`.
- Layer 6 đọc Redis (FOMO) và InfluxDB (Grafana).

## 8. Liên kết layer trước / sau

| Hướng | Layer | Ghi chú |
|---|---|---|
| Trước | [Layer 4](./layer-04-stream-processing.md) | Writer |
| Sau | [Layer 6](./layer-06-business-value.md) | Readers |

Xem thêm: [layers/README.md](./README.md) · [system-overview.md](../system-overview.md)
