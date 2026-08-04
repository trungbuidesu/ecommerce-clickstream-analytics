# Layer 1 – Data Collection (Thu thập dữ liệu)

**Phiên bản:** 1.0  
**Path code dự kiến:** `apps/web`, `loadgen/`  
**Layer sau:** [Layer 2 – Ingestion](./layer-02-ingestion.md)

---

## 1. Mục tiêu layer

Layer 1 tạo và thu thập sự kiện hành vi người dùng trên website e-commerce demo, chuẩn hóa theo data contract, buffer tại client, rồi gửi batch JSON về Ingestion API.

Mục tiêu phụ: giả lập nhiều session đồng thời (Playwright / k6) để kiểm thử pipeline.

---

## 2. Phạm vi / Không thuộc phạm vi

**Thuộc phạm vi:**

- E-commerce website demo (React + Vite + TypeScript + TailwindCSS).
- DataLayer (`window.dataLayer` + `data-track-*`).
- Tracking SDK (buffer + batch sender).
- Traffic generator (Playwright hoặc k6).

**Không thuộc phạm vi:**

- Validate schema phía server / produce Redpanda → Layer 2.
- Tính heatmap, active users, AI/ML → Layer 4–6.
- Xây hệ thống bán hàng hoàn chỉnh (payment thật, inventory, auth production).

---

## 3. Thành phần & công nghệ

| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| E-commerce web | React + Vite + TypeScript | UI sinh hành vi người dùng |
| UI styling | TailwindCSS | Giao diện nhanh, rõ bố cục |
| Tracking SDK | TypeScript | Thu thập, buffer, gửi batch |
| DataLayer | `window.dataLayer` + `data-track-*` | Tách tracking khỏi DOM cụ thể |
| Traffic simulation | Playwright (browser thật) / k6 (HTTP load) | Giả lập nhiều session |

### 3.1. Routes chính

| Route | Trang | Vai trò dữ liệu |
|---|---|---|
| `/` | Home | Banner, category, product impression |
| `/products` | Product listing | Filter, sort, search, click, scroll |
| `/products/:id` | Product detail | **Trọng tâm heatmap**, click, add-to-cart |
| `/cart` | Cart | Cập nhật giỏ hàng |
| `/checkout` | Checkout simulation | Checkout cấp cao; không thu thập nội dung nhạy cảm |

### 3.2. Cấu trúc source dự kiến (`apps/web`)

```text
apps/web/src/
├── pages/
│   ├── Home.tsx
│   ├── ProductList.tsx
│   ├── ProductDetail.tsx
│   ├── Cart.tsx
│   └── Checkout.tsx
├── components/
│   ├── ProductCard.tsx
│   ├── ProductGrid.tsx
│   ├── ProductImage.tsx
│   ├── AddToCartButton.tsx
│   ├── FomoBadge.tsx
│   └── CartSummary.tsx
├── lib/
│   ├── tracker.ts
│   ├── dataLayer.ts
│   ├── session.ts
│   └── eventSchema.ts
└── data/
    └── products.json
```

### 3.3. Product Detail — vùng tương tác chính

Product image, title, price, variant selector, quantity, Add to Cart, reviews, related products. Mỗi vùng quan trọng gắn `data-track-id` / `data-track-zone`.

---

## 4. Luồng dữ liệu trong layer

```text
User / Playwright
    ↓
Website UI
    ↓ (DOM listener hoặc DataLayer.push)
Tracking SDK (normalize + buffer)
    ↓ batch mỗi 200–500ms hoặc đủ max_batch_size
POST /v1/events/batch  →  Layer 2
```

Hai cơ chế sinh event:

1. **DOM listener** — SDK tự gắn (click, mouse_move sampling, scroll…).
2. **DataLayer push** — component chủ động đẩy business event (`add_to_cart`, …).

### 4.1. Tracking abstraction

Không gắn cứng selector kiểu `#buy-btn`. Dùng attribute:

```html
<button
  data-track-id="add-to-cart-button"
  data-track-type="primary-cta"
  data-track-zone="product-detail-right-panel"
>
  Add to cart
</button>
```

### 4.2. Session identity

- `session_id` → `sessionStorage`
- `anonymous_user_id` → `localStorage`
- `user_id_hash` chỉ khi có đăng nhập giả lập
- Không lưu PII (thông tin định danh cá nhân) dạng thô vào event

### 4.3. Mouse sampling & batch

```text
mousemove_sample_interval = 100–200ms
batch_interval = 500ms
max_batch_size = 100 events
max_buffer_size = 1000 events
flush_on_beforeunload = true  (navigator.sendBeacon)
```

Tọa độ theo phần trăm viewport:

```ts
const x_percent = (event.clientX / window.innerWidth) * 100;
const y_percent = (event.clientY / window.innerHeight) * 100;
```

### 4.4. Traffic generator

**Playwright:** mô phỏng session mua hàng thật (mouse move, click `data-track-id`).  
**k6:** bắn trực tiếp batch vào Ingestion API để đo throughput (bỏ qua browser).

Kịch bản session mẫu: Home → Products → Product Detail (mousemove) → Add to Cart → Cart → Checkout → Submit.

Path: `loadgen/playwright/`, `loadgen/k6/`.

---

## 5. Hợp đồng dữ liệu (input / output)

### 5.1. Event taxonomy (tối thiểu)

| `event_type` | Nguồn | Ý nghĩa |
|---|---|---|
| `page_view` | Router / page load | Mở trang |
| `mouse_move` | Pointer (sampled) | Heatmap |
| `click` | DOM click | Click vùng có tracking |
| `product_impression` | Product card | Sản phẩm vào viewport |
| `product_view` | Product detail | Xem chi tiết |
| `add_to_cart` / `remove_from_cart` | Cart actions | Giỏ hàng |
| `checkout_start` / `checkout_submit` | Checkout | Checkout giả lập |
| `scroll_depth` | Scroll listener | Độ cuộn trang |

Event heatmap cần: `page_url`, `session_id`, `timestamp`, `event_type`, `x_percent`, `y_percent`, `viewport_width`, `viewport_height`.

### 5.2. Batch payload (output → Layer 2)

```json
{
  "schema_version": "1.0",
  "batch_id": "batch_01J4ABCD1234",
  "client_timestamp": 1715012345678,
  "session": {
    "session_id": "sess_9876abc123",
    "anonymous_user_id": "anon_456def",
    "user_id_hash": "usr_hash_optional",
    "device_type": "desktop",
    "viewport_width": 1440,
    "viewport_height": 900
  },
  "page": {
    "page_url": "/products/iphone-15-pro",
    "page_type": "product_detail",
    "referrer": "/products"
  },
  "events": [
    {
      "event_id": "evt_01J4E001",
      "event_type": "mouse_move",
      "timestamp": 1715012345678,
      "x_percent": 45.2,
      "y_percent": 30.8,
      "track_id": "product-image-main",
      "track_type": "image",
      "track_zone": "product-detail-left-panel",
      "metadata": {}
    }
  ]
}
```

### 5.3. Privacy & masking

- Không thu thập password, token, nội dung form checkout, thông tin thanh toán, email/SĐT thô.
- Vùng nhạy cảm: `data-track-mask="true"` — SDK bỏ qua tọa độ chi tiết hoặc chỉ ghi event cấp cao.

---

## 6. Cấu hình / thông số mặc định

Xem mục 4.3. Ước lượng: 1 user active ≈ 5–10 `mouse_move`/s (sau sampling). Batching bắt buộc để tránh DDoS chính hệ thống của mình.

---

## 7. Tiêu chí hoàn thành (checklist)

- [ ] Website demo chạy được (≥ 5 route chính).
- [ ] Component quan trọng có `data-track-id`.
- [ ] SDK tạo `session_id`, bắt `page_view`, `mouse_move` (sampling), `click`, `add_to_cart`.
- [ ] SDK gửi batch JSON định kỳ; flush bằng `sendBeacon` khi unload.
- [ ] Không gửi từng mouse event riêng lẻ; batch interval cấu hình được.
- [ ] Schema có `schema_version`, mỗi event có `event_id`.
- [ ] Không ghi dữ liệu nhạy cảm vào payload.
- [ ] Playwright hoặc k6 sinh được traffic giả lập.

---

## 8. Liên kết layer trước / sau

| Hướng | Layer | Ghi chú |
|---|---|---|
| Trước | — | Điểm bắt đầu pipeline |
| Sau | [Layer 2 – Ingestion](./layer-02-ingestion.md) | Nhận `POST /v1/events/batch` |

Xem thêm: [layers/README.md](./README.md) · [system-overview.md](../system-overview.md)
