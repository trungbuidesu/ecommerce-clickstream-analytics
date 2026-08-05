# Đặc tả hệ thống xử lý Clickstream thương mại điện tử

**Phiên bản tài liệu:** 1.0  
**Phạm vi:** hệ thống demo / phòng thí nghiệm (laboratory prototype)

---

## Tóm tắt

Tài liệu này đặc tả một pipeline thu thập và xử lý **clickstream** cho nền tảng thương mại điện tử demo. Hệ thống tách luồng sự kiện hành vi người dùng khỏi mô hình lưu trữ giao dịch truyền thống, xử lý bằng luồng (stream processing), rồi định tuyến kết quả tới các **sink phân tầng** (*tiered sinks*): trạng thái nóng (Redis phục vụ FOMO), chỉ số gần thời gian thực (InfluxDB phục vụ heatmap), và dữ liệu lạnh dạng cột (MinIO/Parquet phục vụ phân tích ngoại tuyến / AI–ML). Phần thực nghiệm đánh giá mức tải nhẹ (k6, 10 VU) cho thấy ingestion ổn định (lỗi HTTP 0%, độ trễ p95 khoảng 8 ms) và các sink nóng/lạnh phản ứng được sau khi có tải.

---

## 1. Đặt vấn đề

### 1.1. Bối cảnh clickstream trong hệ thống thương mại điện tử

Trên nền tảng thương mại điện tử, người dùng tạo ra chuỗi tương tác theo thời gian: xem trang, tìm kiếm, chọn biến thể, thêm giỏ, thanh toán, v.v. Chuỗi sự kiện đó hợp thành **clickstream**—nguồn dữ liệu hành vi phong phú nhưng có vận tốc và khối lượng cao. Sau khi thu thập và phân tích, cùng một nguồn sự kiện có thể phục vụ nhiều mục tiêu nghiệp vụ khác nhau về độ trễ và dạng truy vấn: heatmap UX thời gian thực, gợi ý sản phẩm, phân tích quan tâm sản phẩm, phân tích phễu chuyển đổi, bộ đếm FOMO, và phát hiện bất thường.

![Bối cảnh hệ thống thương mại điện tử và các đầu ra phân tích từ clickstream.](figures/01-boi-canh-clickstream.png)

Hình 1 nhấn mạnh rằng giá trị của clickstream không nằm ở một báo cáo duy nhất, mà ở khả năng **chia sẻ một dòng sự kiện** cho nhiều use case có yêu cầu kỹ thuật khác nhau. Đây là động lực chính để đặc tả một kiến trúc xử lý luồng có phân tầng lưu trữ, thay vì gắn cứng mọi phân tích vào lớp giao dịch của website.

### 1.2. Hạn chế của kiến trúc web truyền thống

Kiến trúc Backend API ghi trực tiếp vào RDBMS/DBMS phù hợp với nghiệp vụ có tính toàn vẹn giao dịch (đơn hàng, người dùng, thanh toán). Với clickstream tốc độ cao và dung lượng lớn, mô hình đó nhanh chóng trở thành điểm nghẽn ghi và không tối ưu cho các dạng truy vấn không gian–thời gian hay huấn luyện mô hình.

Đồng thời, các nhu cầu tiêu thụ clickstream phân thành ít nhất ba nhóm:

| Nhóm nhu cầu | Ví dụ use case | Đặc trưng kỹ thuật |
|---|---|---|
| Đường nhanh (realtime) | Heatmap UX, FOMO counter | Độ trễ thấp, TTL ngắn, truy vấn nhanh |
| Phân tích gần realtime | Funnel, product interest, anomaly | Window aggregation, time-series, dashboard |
| Batch / lịch sử | Recommendation, training set, behavior mining | Lưu dài hạn, quét khối lượng lớn, định dạng cột |

![Mâu thuẫn giữa kiến trúc API–RDBMS truyền thống và các tầng nhu cầu clickstream.](figures/02-van-de-kien-truc-truyen-thong.png)

Hình 2 đặt vấn đề cốt lõi của đặc tả này: **một hệ thống lưu trữ đơn nhất không nên gánh mọi workload clickstream**. Cần kiến trúc phân luồng và phân tầng sink theo mục tiêu tiêu thụ.

---

## 2. Mục tiêu và phạm vi

### 2.1. Mục tiêu hệ thống

1. Thu thập sự kiện hành vi (bao gồm tọa độ tương tác trên viewport) theo cơ chế đệm–gửi theo lô từ phía khách.  
2. Hấp thụ tải đỉnh qua message broker và xử lý bằng Spark Structured Streaming.  
3. Định tuyến kết quả tới sink nóng (FOMO, heatmap) và sink lạnh (Parquet).  
4. Tôn trọng ràng buộc riêng tư cơ bản (lọc / mask vùng nhạy cảm; không lưu nội dung form thanh toán).

### 2.2. Phạm vi đặc tả

**Thuộc phạm vi:** kiến trúc logic, yêu cầu chức năng/phi chức năng, mô hình dữ liệu khái niệm, thiết kế và kết quả thực nghiệm mức phòng thí nghiệm.

**Ngoài phạm vi:** triển khai production trên Kubernetes, đảm bảo SLA thương mại, huấn luyện mô hình ML đầy đủ, và so sánh đối chứng với một stack “Apache-only” độc lập.

---

## 3. Yêu cầu

### 3.1. Yêu cầu chức năng

| Ký hiệu | Mô tả |
|---|---|
| F1 | Thu thập sự kiện clickstream từ website demo (batch phía khách). |
| F2 | Tiếp nhận, kiểm tra hợp lệ nhẹ và đưa sự kiện vào broker. |
| F3 | Xử lý luồng: parse schema, lọc/mask, gán thời gian sự kiện và ô không gian. |
| F4 | Ghi trạng thái nóng phục vụ FOMO theo `page_type`. |
| F5 | Ghi chuỗi thời gian mật độ tương tác (heatmap bins) phục vụ trực quan hóa. |
| F6 | Lưu Parquet thô và tổng hợp phục vụ phân tích / AI–ML ngoại tuyến. |

### 3.2. Yêu cầu phi chức năng

| Ký hiệu | Mô tả |
|---|---|
| NF1 | Hot path hướng tới truy vấn trạng thái với độ trễ thấp (FOMO). |
| NF2 | Window event-time kích thước demo khoảng 5 giây (gần thời gian thực, không cứng realtime tuyệt đối). |
| NF3 | Ingestion stateless: không thực hiện aggregation nghiệp vụ tại API. |
| NF4 | Privacy: loại bỏ/không thu thập vùng nhạy cảm; không ghi PII thô hay nội dung checkout. |
| NF5 | Trong điều kiện lab, pipeline chịu được tải nhẹ API stress mà không sụp đổ sink chính. |

---

## 4. Kiến trúc đề xuất

### 4.1. Tổng quan và tiered sinks

Kiến trúc đề xuất gồm: SDK thu thập trên web, API ingestion, broker Redpanda, Spark Streaming, và ba nhóm sink phân tầng theo mục đích tiêu thụ.

![Kiến trúc tổng thể và phóng to logic Spark Streaming.](figures/03-kien-truc-tiered-sinks.png)

Phần trên của Hình 3 mô tả đường đi end-to-end:

1. **Web SDK** phát sự kiện clickstream.  
2. **Ingestion API** tiếp nhận và đưa vào **Redpanda**.  
3. **Spark Streaming** tiêu thụ, biến đổi và **định tuyến** (routing) tới các sink:  
   - **Hot state:** Redis → FOMO Counter;  
   - **Realtime metrics:** InfluxDB → Realtime Heatmap;  
   - **Cold data:** MinIO (Parquet) → Offline Analytics / AI–ML.

Đây chính là **tiered sinks**: các đích ghi được chọn theo workload (độ trễ, TTL, mô hình truy vấn), bắt đầu phân nhánh rõ sau giai xử lý Spark—không phải sau lớp giao dịch website.

### 4.2. Logic xử lý trong Spark (zoom-in)

Phần dưới Hình 3 đặc tả chuỗi biến đổi:

| Bước | Vai trò |
|---|---|
| Read stream | Đọc sự kiện thô từ topic raw-events |
| Parse JSON + schema | Chuẩn hóa cấu trúc theo hợp đồng dữ liệu |
| Filter & Mask | Loại sự kiện không hợp lệ / vùng nhạy cảm |
| `event_time`, `bin_x`, `bin_y` | Gắn thời gian sự kiện và ô lưới không gian trên viewport |
| Nhánh cold | Ghi Parquet thô (raw) lên object storage |
| Heatmap filter | Chỉ giữ sự kiện có tọa độ phù hợp heatmap |
| Window 5s + aggregation | Tumbling window: `count`, `active_sessions` (xấp xỉ) |

Kết quả aggregation phục vụ sink nóng (Redis/Influx) và bản ghi tổng hợp lạnh (Parquet agg). Watermark (độ trễ cho phép của dữ liệu muộn) bổ sung cho cửa sổ event-time, giúp giải phóng trạng thái cửa sổ khi chạy lâu.

---

## 5. Mô hình dữ liệu (khái niệm)

Mỗi lô gửi từ phía khách mang thông tin phiên và danh sách sự kiện. Các trường khái niệm bắt buộc cho đặc tả gồm:

| Thành phần | Trường tiêu biểu | Ý nghĩa |
|---|---|---|
| Hợp đồng | `schema_version` | Phiên bản schema để tiến hóa có kiểm soát |
| Phiên | `session_id`, định danh ẩn danh | Gom hành vi theo phiên |
| Trang | `page_url`, `page_type` | Ngữ cảnh trang; FOMO theo `page_type` |
| Sự kiện | `event_id`, `event_type`, `timestamp` | Định danh và thời điểm hành vi |
| Không gian | `x_percent`, `y_percent` | Tọa độ tương đối viewport (0–100) phục vụ binning |

Event-time dùng cho windowing lấy từ dấu thời gian sự kiện phía khách; processing-time chỉ dùng cho lịch micro-batch của engine.

---

## 6. Thiết kế thực nghiệm

### 6.1. Mục tiêu thực nghiệm

Kiểm chứng, trong điều kiện phòng thí nghiệm, rằng pipeline phân tầng: (i) chịu được tải API stress mức nhẹ; (ii) hot path (FOMO/heatmap) có tín hiệu sau tải; (iii) cold path Parquet tiếp tục ghi nhận dữ liệu; (iv) tài nguyên container không biểu hiện sụp đổ rõ trong cửa sổ đo.

### 6.2. Hệ thống dưới kiểm thử và yếu tố độc lập

- **SUT:** toàn bộ pipeline đã mô tả (ingestion, broker, Spark, Redis, InfluxDB, MinIO, FOMO).  
- **Workload:** stress HTTP trực tiếp lên API ingestion bằng k6 (bỏ qua trình duyệt).  
- **Intensity:** mức *light* = 10 Virtual Users (VU), thời lượng steady khoảng năm phút (có giai đoạn tăng/giảm tải).  
- **Baseline trong SUT:** thu thập snapshot *idle* trước tải và *post* sau tải (không dùng stack đối thủ).

### 6.3. Chỉ số và tiêu chí chấp nhận (SLO demo)

| Nhóm | Chỉ số |
|---|---|
| Ingestion | Throughput (req/s), latency avg/p50/p95/max, tỷ lệ lỗi HTTP, tỷ lệ check thành công |
| Hot path | FOMO `active_users` theo `page_type`; số điểm heatmap gần đây |
| Cold path | Số đối tượng Parquet thô / tổng hợp |
| Ops | CPU ratio và RAM container sau tải |

| SLO | Điều kiện demo |
|---|---|
| SLO-1 | Tỷ lệ lỗi HTTP &lt; 1% (mức medium là mục tiêu chính thức; light dùng để kiểm chứng sơ bộ) |
| SLO-2 | FOMO `active_users &gt; 0` trong khoảng ≤ 60 giây sau traffic có ngữ cảnh phù hợp |
| SLO-3 | Không quan sát OOM / vòng restart Spark trong cửa sổ đo |
| SLO-4 | Cold path vẫn sống (số đối tượng Parquet không “đứng yên về 0” sau tải) |

---

## 7. Kết quả thực nghiệm

Thực nghiệm mức *light* (10 VU) cho kết quả tổng hợp như bảng dưới. Các hình tiếp theo trình bày chi tiết từng khía cạnh đánh giá.

| Chỉ số | Giá trị quan sát |
|---|---|
| Số yêu cầu HTTP | 6 843 |
| Throughput trung bình | ≈ 22,8 req/s |
| Tỷ lệ lỗi HTTP | 0,00% |
| Checks (status 2xx) | 100% |
| Latency avg / p50 / p95 / max | 6,72 / 6,53 / 8,13 / 51,7 ms |
| FOMO `active_users` (idle → post) | 0 → 17 |
| Điểm Influx heatmap (~15 phút) | 1 → 354 |
| Đối tượng MinIO raw / agg | 66 → 125 / 56 → 115 |
| RAM Spark (snapshot post) | ≈ 1,4 GiB |

### 7.1. Độ trễ ingestion

![Phân bố độ trễ HTTP của ingestion dưới tải light (avg, p50, p95, max).](figures/04-latency.png)

Phần lớn yêu cầu hoàn thành dưới 10 ms (p50 ≈ 6,5 ms; p95 ≈ 8,1 ms). Giá trị max ≈ 52 ms phản ánh đuôi phân phối / nhiễu tạm thời, không đại diện cho trải nghiệm điển hình. Với mục tiêu lab, đuôi ngắn của p95 cho thấy API ingestion không phải điểm nghẽn chính ở mức 10 VU.

### 7.2. Thông lượng và độ tin cậy

![Các chỉ số KPI throughput và độ tin cậy.](figures/05-throughput-kpi.png)

Hình 5 tóm tắt bốn tín hiệu đồng thời: thông lượng ≈ 22,8 req/s; tổng 6 843 yêu cầu; lỗi 0%; kiểm tra 2xx đạt 100%. Kết quả hỗ trợ kết luận rằng, ở mức light, kênh ghi sự kiện ổn định về mặt đúng đắn giao thức HTTP.

### 7.3. Phản ứng hot path và cold path (idle so với post)

![So sánh idle và post: FOMO, Influx, MinIO raw/agg.](figures/06-idle-vs-post.png)

Sau khoảng năm phút stress, FOMO tăng từ 0 lên 17; số điểm heatmap tăng mạnh; số đối tượng Parquet thô và tổng hợp đều tăng. Điều này chứng tỏ **cả ba tầng sink** nhận được hậu quả của tải—đúng kỳ vọng kiến trúc phân tầng, dù thang đo tuyệt đối giữa các chuỗi không cùng đơn vị (cần đọc theo hướng “có tín hiệu / tăng trưởng”, không so sánh ngang giá trị FOMO với số điểm Influx).

### 7.4. CPU container sau tải

![Tỷ lệ CPU các thành phần container (snapshot post).](figures/07-container-cpu.png)

Snapshot cho thấy InfluxDB, Spark và Redpanda nằm trong nhóm tiêu thụ CPU đáng chú ý hơn các thành phần phụ trợ. Đây là quan sát nhất quán với vai trò ghi time-series và xử lý cửa sổ. Kết quả mang tính điểm thời gian, không thay thế hồ sơ theo chuỗi thời gian đầy đủ.

### 7.5. Bộ nhớ container sau tải

![Dung lượng RAM các thành phần (MiB, snapshot post).](figures/08-container-ram.png)

Spark chiếm phần lớn bộ nhớ (khoảng 1,4 GiB trong lần đo), tiếp theo là Redpanda; Redis giữ footprint nhỏ—phù hợp vai trò trạng thái nóng chọn lọc. Trong cửa sổ quan sát không ghi nhận vòng restart do OOM.

### 7.6. Đối chiếu SLO demo

![Trạng thái bốn SLO ở cường độ light.](figures/09-slo-status.png)

Ở mức light, các tiêu chí FOMO, cold path và ổn định Spark đạt; tiêu chí lỗi HTTP đạt với tỷ lệ 0% (mức medium chưa được chạy trong báo cáo này, nên kết luận SLO-1 “chính thức” vẫn cần bổ sung thực nghiệm).

### 7.7. Sơ đồ bố trí thí nghiệm

![Luồng thí nghiệm từ bộ tạo tải tới các sink phân tầng.](figures/10-pipeline-thi-nghiem.png)

Hình 10 nhắc lại rằng thực nghiệm đánh giá **toàn đường đi** tới tiered sinks, không chỉ điểm cuối ingestion. Chú thích kèm (6 843 batch, 0% lỗi, FOMO 0→17) liên kết trực quan giữa bố trí thí nghiệm và kết quả định lượng.

### 7.8. Thảo luận ngắn

Trong điều kiện phòng thí nghiệm và tải nhẹ, các quan sát ủng hộ giả thuyết thiết kế: kênh ingestion chịu tải ổn định; Spark vẫn đẩy được tín hiệu tới Redis/Influx/MinIO; tài nguyên bị chi phối chủ yếu bởi Spark và broker/time-series. Kết quả **không** ngoại suy trực tiếp sang production scale, nhưng đủ để xác nhận tính khả thi của đặc tả kiến trúc phân tầng ở mức demo.

---

## 8. Hạn chế

1. Hệ thống mới ở mức **demo / lab**, chưa được kiểm chứng ở quy mô production.  
2. Nhiều thành phần dịch vụ làm **tăng chi phí và độ phức tạp vận hành**.  
3. Spark theo mô hình **micro-batch** nên độ trễ thuộc lớp **near real-time**, không phải cứng realtime từng sự kiện.  
4. Dữ liệu click/chuột đòi hỏi xử lý **nhiễu**, phân biệt **bot**, và tuân thủ **privacy** sâu hơn mức prototype hiện tại.

---

## 9. Định hướng trong tương lai

1. Bổ sung **Schema Registry**, **DLQ** (dead-letter queue) và giám sát vận hành thống nhất.  
2. Tăng cường **privacy masking** và chính sách **data retention**.  
3. **Chuẩn hóa heatmap** theo viewport và/hoặc vùng DOM, giảm phụ thuộc lưới phần trăm thô.  
4. Khai thác **ML trên cold path**: recommendation, anomaly detection.  
5. Triển khai production với **Kubernetes** và **autoscaling**.

---

## 10. Kết luận

Đặc tả trình bày một pipeline clickstream thương mại điện tử dựa trên xử lý luồng và **sink phân tầng** nhằm phục vụ đồng thời trải nghiệm realtime (FOMO, heatmap) và lưu trữ lạnh phục vụ phân tích / AI–ML. Thực nghiệm mức nhẹ cho thấy ingestion ổn định và các sink phản ứng đúng hướng kỳ vọng. Các hạn chế về quy mô, chi phí vận hành, độ trễ micro-batch và privacy định hướng rõ các bước hoàn thiện tiếp theo.

---

*Hết tài liệu đặc tả.*
