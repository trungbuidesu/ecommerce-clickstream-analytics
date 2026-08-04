# Khái niệm Stream Processing (Layer 4)

Giải thích ngắn các thuật ngữ dùng trong job Spark Structured Streaming của repo này. Code tham chiếu: [`apps/spark-jobs/streaming/`](../apps/spark-jobs/streaming/).

Tổng quan hệ thống: [README.md](../README.md) · Runbook: [GETTING_STARTED.md](./GETTING_STARTED.md).

---

## 1. Ba “cửa sổ thời gian” dễ nhầm

Trong pipeline có **ba khoảng thời gian khác nhau**. Không nên gọi cả ba là “một lần capture”.

| Khái niệm | Ở đâu | Default demo | Ý nghĩa |
|---|---|---|---|
| **SDK batch** | Tracking SDK (`apps/web`) | ~200–500ms | Browser gom nhiều event rồi POST một lần lên Ingestion API |
| **Micro-batch trigger** | Spark `trigger(processingTime=…)` | 5 seconds | Bao lâu Spark **chạy một vòng** xử lý dữ liệu đã đọc từ Redpanda |
| **Event-time window** | Spark `window(event_time, …)` | 5 seconds | Gom event theo **thời điểm xảy ra trên client** để aggregate heatmap / active sessions |

```text
Timeline (minh họa)

Browser:  [batch] [batch] [batch] ...     ← SDK flush ~200–500ms
Spark job:    |---- tick ----|---- tick ----|  ← processingTime 5s
Event-time: |-- W0 --|-- W1 --|-- W2 --| ...  ← tumbling window 5s theo timestamp event
```

- Nhiều SDK batch có thể rơi vào **cùng một** event-time window.
- Một micro-batch Spark có thể đóng / cập nhật **nhiều** window (tùy watermark và dữ liệu đến muộn).

---

## 2. Event time vs processing time

- **Event time** — thời điểm hành vi xảy ra trên client (`timestamp` trong payload → cột `event_time`). Window aggregation dùng mốc này.
- **Processing time** — đồng hồ máy chạy Spark. Dùng cho `trigger` (lịch micro-batch), không dùng để group heatmap.

Lý do tách: event có thể đến muộn (mạng, batch SDK, backpressure). Gom theo event time giúp heatmap phản ánh “khi user làm gì”, không phải “khi Spark vừa đọc được”.

---

## 3. Window (tumbling window)

**Window** = khoảng thời gian **không chồng** (tumbling) trên `event_time`.

Trong code (`aggregate_heatmap_windows`):

- Group theo `window(event_time, WINDOW_DURATION)` + `page_type` + `bin_x` + `bin_y`
- Tính `count` và `approx_count_distinct(session_id)` → `active_sessions`
- Default: `WINDOW_DURATION=5 seconds`

Ví dụ: mọi mouse move có event time trong `[10:00:00, 10:00:05)` cùng `page_type` và cùng ô lưới → cộng vào một hàng aggregate.

**Không phải** “một lần Playwright capture” hay “một HTTP batch từ SDK”.

---

## 4. Watermark

**Watermark** = ngưỡng “dữ liệu muộn còn được nhận bao lâu” trước khi Spark coi window đủ ổn định để tiến về phía trước.

- Cấu hình: `WATERMARK_DELAY` (default **30 seconds**)
- Gọi: `withWatermark("event_time", watermark_delay)`

Ý nghĩa thực tế:

1. Event đến trễ trong khoảng watermark vẫn có thể cập nhật window tương ứng.
2. Event quá muộn so với watermark có thể bị bỏ khỏi aggregation đúng window đó.
3. Watermark giúp Spark **không giữ state window mãi mãi** (tránh OOM khi chạy lâu).

Watermark **không** thay thế SDK batch và **không** phải kích thước ô heatmap.

---

## 5. Bin (spatial binning)

**Bin** = ô lưới **không gian** trên viewport (%), phục vụ heatmap.

- Input: `x_percent`, `y_percent` (0–100)
- Output: `bin_x = floor(x_percent / BIN_SIZE)`, `bin_y = floor(y_percent / BIN_SIZE)`
- Default: `BIN_SIZE=10` → lưới logic khoảng 10×10 ô

```text
Viewport %          bin_size=10
x=23%, y=47%   →   bin_x=2, bin_y=4
x=29%, y=41%   →   bin_x=2, bin_y=4   (cùng ô → cộng count)
```

Chỉ event có tọa độ hợp lệ và thuộc loại heatmap (`mouse_move`, `click`, …) mới vào nhánh aggregate; xem `heatmap_events` trong `transform.py`.

---

## 6. Redpanda và “Kafka source”

Broker của demo là **Redpanda**, không phải Apache Kafka broker.

Spark vẫn dùng `format("kafka")` vì Redpanda **tương thích Kafka protocol**. Đó là tên connector API, không có nghĩa stack đang chạy Kafka.

Topic default: `clickstream.raw-events`.

---

## 7. Luồng xử lý gắn với khái niệm trên

```text
Redpanda (clickstream.raw-events)
  → Parse JSON + schema
  → Filter & mask (invalid / sensitive zones)
  → event_time + bin_x / bin_y
        ├─ Cold: MinIO raw/ Parquet
        └─ Heatmap filter
              → watermark + tumbling window 5s
              → agg (count, active_sessions)
                    → Redis  (page:{page_type}:active_users)
                    → Influx (heatmap_bins)
                    → MinIO  agg/ Parquet
```

Chi tiết layer: [agent-documents/layers/layer-04-stream-processing.md](../agent-documents/layers/layer-04-stream-processing.md).

---

## 8. Biến môi trường liên quan

| Biến | Default | Vai trò |
|---|---|---|
| `WINDOW_DURATION` | `5 seconds` | Độ dài event-time window |
| `WATERMARK_DELAY` | `30 seconds` | Cho phép data trễ tối đa ~ |
| `BIN_SIZE` | `10` | Kích thước ô lưới viewport % |
| `KAFKA_TOPIC` | `clickstream.raw-events` | Topic Redpanda (Kafka API) |

Nguồn: [`apps/spark-jobs/streaming/config.py`](../apps/spark-jobs/streaming/config.py), `.env.example` / `.env.docker`.

---

## 9. Checklist hiểu nhanh

- [ ] Window 5s ≠ SDK batch 200–500ms ≠ “một lần capture”
- [ ] Bin = không gian (`bin_x`/`bin_y`); window = thời gian
- [ ] Watermark = chính sách data muộn + giải phóng state
- [ ] Trigger 5s = lịch micro-batch Spark (processing time)
- [ ] `format("kafka")` = connector; broker = Redpanda
