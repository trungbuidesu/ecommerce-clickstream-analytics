# Layer 6 – Business Value (Giá trị nghiệp vụ)

**Phiên bản:** 1.0  
**Path code dự kiến:** `apps/web` (FOMO UI), `apps/fomo-api` (optional), `infra/grafana`  
**Layer trước:** [Layer 5 – Storage Tiering](./layer-05-storage-tiering.md)  
**Layer sau:** — (tầng khai thác cuối)

---

## 1. Mục tiêu layer

Layer 6 biến dữ liệu đã lưu thành giá trị người dùng / demo đồ án nhìn thấy được:

1. **FOMO UI** — số active users **theo `page_type`** (vd. `product_detail`), không theo từng SKU/product_id. Ví dụ: “120 người đang xem các trang product detail” (đọc Redis key `page:{page_type}:active_users`, latency thấp).
2. **Grafana Heatmap** — dashboard realtime / near-realtime từ InfluxDB (clickstream business metrics).
3. **Grafana Containers** — CPU/RAM container qua cAdvisor → Prometheus (infra metrics; tách khỏi heatmap).
4. **AI / ML Pipeline** — đọc Parquet trên MinIO cho recommendation hoặc phân tích hành vi (phạm vi đồ án: pipeline đọc được dữ liệu cold path).

---

## 2. Phạm vi / Không thuộc phạm vi

**Thuộc phạm vi:**

- Component `FomoBadge` trên web + API đọc Redis (nếu tách `fomo-api`).
- Dashboard Grafana (heatmap theo page / zone).
- Job hoặc notebook đọc MinIO Parquet (proof-of-concept ML).

**Không thuộc phạm vi:**

- Thu thập event (L1) hay ingestion (L2).
- Tự train production recommender phức tạp (trừ khi đồ án mở rộng tường minh).

---

## 3. Thành phần & công nghệ

| Thành phần | Công nghệ | Nguồn dữ liệu |
|---|---|---|
| FOMO badge | React + `fomo-api` | Redis `page:{page_type}:active_users` |
| Heatmap dashboard | Grafana | InfluxDB `heatmap_bins` |
| Containers dashboard | Grafana + Prometheus + cAdvisor | Container CPU/RAM |
| ML / analytics | Python batch | MinIO Parquet |

---

## 4. Luồng dữ liệu trong layer

```text
Redis  --low latency query--> FOMO UI / fomo-api   (page_type scope)
InfluxDB --Flux--------------> Grafana Heatmap      (clickstream)
cAdvisor --> Prometheus -----> Grafana Containers   (CPU/RAM containers)
MinIO   --batch/ad-hoc read--> AI/ML pipeline
```

**Phân biệt:** clickstream metrics (`heatmap_bins` / FOMO Redis) ≠ container metrics (cAdvisor/Prometheus).
---

## 5. Hợp đồng dữ liệu (input / output)

**Input:** key/time-series/objects từ Layer 5.

**Output:**

| Sản phẩm | Output | Ghi chú |
|---|---|---|
| FOMO | Số liệu hiển thị trên UI | Không block UX nếu Redis chậm — fallback an toàn |
| Grafana | Panel heatmap | Theo `page_url`, cửa sổ thời gian |
| ML | Dataset / model artifact | Đọc Parquet; không phụ thuộc Hot Path |

Chi tiết API FOMO chốt khi implement — tránh bịa endpoint trước khi có code.

---

## 6. Cấu hình / thông số mặc định (định hướng)

- FOMO poll interval phía client: vài giây (ví dụ 2–5s) — cân bằng UX và tải Redis.
- Grafana refresh: vài giây–vài chục giây tùy demo.
- ML: batch theo lịch hoặc chạy tay trong demo.

---

## 7. Tiêu chí hoàn thành (checklist)

- [ ] FOMO hiển thị số active users từ Redis trên Product Detail (hoặc tương đương).
- [ ] Grafana có dashboard heatmap đọc InfluxDB.
- [ ] Có ít nhất một đường đọc Parquet từ MinIO cho analytics/ML demo.
- [ ] Lỗi Hot Path không làm sập trang mua hàng (graceful degradation).

---

## 8. Liên kết layer trước / sau

| Hướng | Layer | Ghi chú |
|---|---|---|
| Trước | [Layer 5](./layer-05-storage-tiering.md) | Redis / Influx / MinIO |
| Sau | — | End of pipeline |

Xem thêm: [layers/README.md](./README.md) · [system-overview.md](../system-overview.md)
