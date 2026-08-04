# AGENTS.md — Orchestration

Hướng dẫn bắt buộc cho AI agent khi làm việc trong repo **ecommerce-clickstream-analytics**.

---

## 1. Dự án là gì?

Pipeline **clickstream** e-commerce demo: thu thập hành vi (chuột, click, cart), đưa qua Ingestion → Redpanda → Spark, rồi phân nhánh **Hot Path** (Redis / InfluxDB → FOMO & Grafana heatmap) và **Cold Path** (MinIO Parquet → AI/ML).

Chi tiết: [agent-documents/system-overview.md](./agent-documents/system-overview.md).

---

## 2. Thứ tự đọc tài liệu (bắt buộc)

Trước khi sửa code hoặc đề xuất thiết kế, đọc theo thứ tự:

1. [agent-documents/system-overview.md](./agent-documents/system-overview.md) — bức tranh hệ thống  
2. [agent-documents/layers/README.md](./agent-documents/layers/README.md) — map 6 layer  
3. **File layer liên quan tới task** trong `agent-documents/layers/`  
4. [agent-documents/repository-structure.md](./agent-documents/repository-structure.md) — đặt code đúng chỗ  
5. [agent-documents/coding-rules.md](./agent-documents/coding-rules.md) và [commit-rules.md](./agent-documents/commit-rules.md)  

Mục lục đầy đủ: [agent-documents/README.md](./agent-documents/README.md).

---

## 3. Mapping task → layer → thư mục

| Task kiểu | Layer | Thư mục |
|---|---|---|
| UI shop, Tracking SDK, DataLayer | 1 | `apps/web` |
| Playwright / k6 giả lập | 1 | `loadgen/` |
| HTTP batch API, produce Kafka | 2 | `apps/ingestion-api` |
| Topic / broker config | 3 | `infra/redpanda`, `docker-compose.yml` |
| Windowing, binning, routing | 4 | `apps/spark-jobs` |
| Redis / Influx / MinIO | 5 | `infra/*` |
| FOMO badge / API | 6 | `apps/web`, `apps/fomo-api` |
| Grafana dashboard | 6 | `infra/grafana` |
| Shared event schema | — | `packages/event-schema` |
| Spec / rules | — | `agent-documents/`, `.cursor/rules/` |
| Báo cáo LaTeX | — | `documents/` (không lẫn với agent-documents) |

---

## 4. Ràng buộc phạm vi

- Layer 1–2 có đặc tả chi tiết — ưu tiên implement đúng contract.
- Layer 3–6 có thể mới ở mức thiết kế: **không bịa** API, schema sink, hoặc endpoint chưa có trong docs/code.
- Ingestion phải **stateless**; không nhét business aggregation vào API.
- SDK phải **batch** (200–500ms); không flood từng mouse event.
- Comments trong code: tiếng Anh. Tài liệu agent: tiếng Việt + thuật ngữ English.

---

## 5. Cursor rules (mirror)

Các rule luôn áp dụng:

- [`.cursor/rules/coding.mdc`](./.cursor/rules/coding.mdc) ← nguồn [coding-rules.md](./agent-documents/coding-rules.md)
- [`.cursor/rules/commit.mdc`](./.cursor/rules/commit.mdc) ← nguồn [commit-rules.md](./agent-documents/commit-rules.md)

**Khi đổi quy ước:** cập nhật cả Markdown nguồn và file `.mdc`.

---

## 6. Commit & PR

- Chỉ commit / push / tạo PR khi người dùng yêu cầu rõ.
- Tuân [commit-rules.md](./agent-documents/commit-rules.md).

---

## 7. Checklist nhanh trước khi kết thúc task

- [ ] Đã đọc layer spec đúng với thay đổi  
- [ ] Code nằm đúng path monorepo  
- [ ] Không phá `schema_version` / data contract  
- [ ] Không log hoặc lưu dữ liệu nhạy cảm  
- [ ] Nếu sửa rules: Markdown + `.mdc` đồng bộ  
