# Coding Rules (Quy ước viết code)

Nguồn chuẩn cho developer và AI agent. Mirror Cursor: [`.cursor/rules/coding.mdc`](../.cursor/rules/coding.mdc) (`alwaysApply: true`).

Khi sửa file này, **cập nhật đồng bộ** file `.mdc`.

---

## 1. Nguyên tắc chung

- Viết theo **functional style** khi ngôn ngữ hỗ trợ (hàm thuần, ít side-effect không cần thiết).
- Mọi comment trong code phải bằng **tiếng Anh**.
- Chỉ sửa phần liên quan tới task — không refactor / format hàng loạt file không liên quan.
- Không xóa khoảng trắng / indent ngoài vùng đang sửa.
- Không commit secrets (`.env`, credential files). Dùng `.env.example`.

---

## 2. Stack mặc định

| Thành phần | Công nghệ |
|---|---|
| Web (Layer 1) | React + Vite + TypeScript + TailwindCSS |
| Tracking SDK | TypeScript trong `apps/web` |
| Ingestion (Layer 2) | FastAPI |
| Broker | Redpanda (Kafka-compatible) |
| Processing (Layer 4) | Apache Spark Structured Streaming |
| Storage | Redis, InfluxDB, MinIO |

Đặt code đúng thư mục theo [repository-structure.md](./repository-structure.md).

---

## 3. Ranh giới layer (Layer boundaries)

- **Ingestion API:** stateless; validate + normalize + produce thôi. Không heatmap, không active-user aggregation, không gọi ML.
- **Tracking SDK:** bắt buộc buffer + batch (khoảng 200–500ms); không gửi từng `mouse_move` raw.
- **Spark:** là nơi windowing / binning / routing — không nhét logic này vào API.
- Chưa có code Layer 3–6: chỉ implement theo spec; **không bịa** API/endpoint chưa được mô tả.

---

## 4. Data & privacy

- Mọi payload có `schema_version`.
- Event cần `event_id`, `session_id`, timestamp phù hợp (`event_timestamp` / `ingest_timestamp` sau ingestion).
- Không đưa password, token, nội dung form checkout, PII thô vào log hoặc payload.
- Tôn trọng `data-track-mask="true"` phía client.

---

## 5. Style nhanh theo ngôn ngữ

**TypeScript / React**

- Functional components; tách logic tracking khỏi UI khi hợp lý (`lib/tracker`, `lib/dataLayer`).
- Gắn `data-track-id` cho vùng tương tác quan trọng.

**Python / FastAPI**

- Pydantic cho request/response models.
- Handler mỏng; validation và producer tách module rõ.

---

## 6. Cấu trúc code (god files / circular / mixed concerns)

- Tránh **god file**: ví dụ một `tracker.ts` / `main.py` > ~300–400 dòng ôm UI + buffer + network + schema — tách theo trách nhiệm.
- Tránh **god object**: một class/module nắm session + DOM + batch + retry + privacy cùng lúc.
- Tránh **mixed concerns** trong cùng một file: một file = một concern chính (UI *hoặc* tracking *hoặc* schema *hoặc* HTTP producer). Không nhét component React + DataLayer + fetch + event schema vào chung một file.
- Types / contract dùng chung → `packages/event-schema` hoặc module schema riêng (`lib/eventSchema.ts`); được gom nhiều type *cùng domain* trong một file schema — không rải/copy schema vào từng component.
- Tránh **circular import** giữa `apps/*` (web ↛ ingestion; ingestion ↛ spark).
- Dependency **một chiều** theo layer: L1 → L2 → L3 → L4 → L5 → L6.
- Shared contract chỉ qua `packages/event-schema` — không copy schema lung tung giữa các app.
- **Typing chặt:** TypeScript dùng `strict`; hạn chế `any` (ưu tiên `unknown` + narrow). Python: request/response qua Pydantic; tránh `dict` “túi bụi” cho event contract.

---

## 7. Anti-patterns cần tránh

| Tránh | Làm thay |
|---|---|
| Gửi từng `mouse_move` / không batch | Buffer + batch 200–500ms (hoặc đủ `max_batch_size`) |
| Tracking gắn cứng selector DOM (`#buy-btn`) | Dùng `data-track-id` / DataLayer |
| Aggregation, heatmap, active-users trong FastAPI | Đẩy sang Spark (Layer 4) |
| Lưu session/state dài hạn trong Ingestion | Giữ API **stateless**; state chỉ ở client / store đúng layer |
| Đổi data contract một phía hoặc bỏ `schema_version` | Cập nhật web + API (+ schema package) cùng phiên bản |
| Log / payload password, token, form checkout, PII thô | Mask hoặc không thu thập; tôn trọng `data-track-mask` |
| Nhét Spark job / loadgen vào `apps/web` | Đúng path: `apps/spark-jobs`, `loadgen/` |
| Bịa endpoint / sink API Layer 3–6 khi chưa có spec/code | Chỉ implement theo docs hiện có; mở rộng spec trước |

---

## 8. Kiểm tra trước khi coi là xong

- Thay đổi khớp layer và path trong tài liệu.
- Không phá data contract giữa web ↔ ingestion ↔ broker.
- Đã đọc layer spec liên quan trong `agent-documents/layers/`.
- Không vi phạm mục 6 (cấu trúc) và mục 7 (anti-patterns).
