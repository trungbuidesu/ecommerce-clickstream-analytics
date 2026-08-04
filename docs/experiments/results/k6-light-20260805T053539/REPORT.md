# Báo cáo thực nghiệm k6 light — `k6-light-20260805T053539`

**UTC chạy:** 2026-08-04T22:35 → 22:41 (idle → load 5′ → post collect)  
**git SHA:** `4614a63`  
**SUT:** pipeline hiện tại (Ingestion host `:8000` + Compose Redpanda/Spark/Redis/Influx/MinIO/FOMO)  
**Tool:** k6 `v0.54.0` (`tools/k6/k6.exe`) · script [`loadgen/k6/batch_events.js`](../../loadgen/k6/batch_events.js)  
**Protocol:** [EXPERIMENT_DESIGN.md](../EXPERIMENT_DESIGN.md)

---

## 1. Mục tiêu cell này

Đo **API stress light** (10 VUs) lên `POST /v1/events/batch`, rồi kiểm tra hot/cold path và SLO demo.

```mermaid
flowchart LR
  subgraph load [Loadgen]
    K6[k6_10VUs]
  end
  subgraph sut [SUT]
    API[Ingestion_8000]
    RP[Redpanda]
    Spark[Spark]
    Redis[Redis]
    Influx[InfluxDB]
    MinIO[MinIO]
    FOMO[FOMO_API]
  end
  K6 -->|"6843 batches"| API
  API --> RP --> Spark
  Spark --> Redis
  Spark --> Influx
  Spark --> MinIO
  Redis --> FOMO
```

---

## 2. Timeline chạy

```mermaid
sequenceDiagram
  participant Eval as collect_run
  participant K6 as k6
  participant API as Ingestion
  participant Spark as Spark
  participant FOMO as FOMO_API

  Eval->>Eval: metrics-idle (FOMO=0)
  K6->>API: ramp 0→10 VUs / 5m
  API-->>Spark: produce raw-events
  Spark-->>FOMO: Redis active_users
  Eval->>Eval: wait ~30s
  Eval->>FOMO: metrics-post (FOMO=17)
```

| Phase | Thời gian | Việc |
|---|---|---|
| Idle baseline | ~T0 | `collect_run --label idle` |
| Steady k6 light | ~5 phút | 10 VUs, stages ramp |
| Cooldown + collect | +30s | `collect_run --label post` + summarize |

---

## 3. Kết quả k6 (Ingestion)

| Metric | Giá trị |
|---|---|
| Iterations / HTTP requests | **6843** |
| Throughput | **~22.8 req/s** |
| HTTP failed | **0.00%** (0/6843) |
| Checks `status is 2xx` | **100%** |
| Latency avg | **6.72 ms** |
| Latency p50 (med) | **6.53 ms** |
| Latency p95 | **8.13 ms** |
| Latency p99 | _(xem summary export; p95≪2s threshold)_ |
| Latency max | **51.7 ms** |
| Max VUs | 10 |
| Data sent / received | ~13 MB / ~2.0 MB |

```mermaid
flowchart LR
  avg["avg<br/>6.72 ms"]
  p50["p50<br/>6.53 ms"]
  p95["p95<br/>8.13 ms"]
  mx["max<br/>51.7 ms"]
  avg --- p50 --- p95 --- mx
```

> `xychart-beta` không được Mermaid preview (Cursor) hỗ trợ ổn định — dùng flowchart tương đương. Raw: `k6-summary.json` (gitignored); số liệu từ stdout k6 + export.

---

## 4. Snapshots idle vs post

| Metric | Idle | Post | Δ |
|---|---|---|---|
| FOMO `active_users` (`product_detail`) | **0** | **17** | +17 |
| Redis `page:*:active_users` keys | 0 | 1 | key `page:product_detail:active_users=17` |
| Influx `heatmap_bins` count ~15m | 1 | **354** | +353 |
| MinIO `raw/` objects | 66 | **125** | +59 |
| MinIO `agg/` objects | 56 | **115** | +59 |
| MinIO raw bytes | ~0.37 MB | ~3.36 MB | ↑ |
| Spark sink_fail (log hint) | — | **0** | ok |
| Spark agg_batch_done (log hint) | — | 3 | ok |

```mermaid
flowchart TB
  subgraph idle [Idle]
    I1[FOMO_0]
    I2[Influx_1]
    I3[MinIO_raw_66]
  end
  subgraph post [Post_k6_light]
    P1[FOMO_17]
    P2[Influx_354]
    P3[MinIO_raw_125]
  end
  idle -->|"5m API stress"| post
```

---

## 5. Ops — CPU / RAM (post snapshot)

Prometheus `dockerstats_*` (một thời điểm sau load):

| Container | CPU ratio | RAM |
|---|---|---|
| clickstream-spark | 0.57 | **~1.38 GiB** (1482 MB) |
| clickstream-redpanda | 0.37 | ~395 MB |
| clickstream-influxdb | 2.80 | ~58 MB |
| clickstream-minio | 0.07 | ~97 MB |
| clickstream-redis | 0.20 | ~3.4 MB |
| clickstream-grafana | 0.80 | ~99 MB |

Không thấy OOM/restart Spark trong cửa sổ chạy (container vẫn `Up`).

---

## 6. SLO checklist

| ID | Tiêu chí | Kết quả | Ghi chú |
|---|---|---|---|
| SLO-1 | k6 error% &lt; 1% (medium) | **pass (light)** | 0% errors; medium chưa chạy cell này |
| SLO-2 | FOMO `active_users > 0` ≤ 60s | **pass** | idle 0 → post 17 sau load + ~30s |
| SLO-3 | Không Spark OOM/restart (medium) | **pass (smoke light)** | `sink_fail_lines=0` |
| SLO-4 | MinIO cold path sống | **pass** | raw/agg object count tăng rõ |

---

## 7. Kết luận

1. Ingestion chịu **~23 batch/s** với 10 VUs, latency p95 **~8 ms**, **0% lỗi**.
2. Hot path: Redis/FOMO và Influx heatmap nhận dữ liệu sau Spark window.
3. Cold path: MinIO `raw/` + `agg/` tăng song song với tải.
4. Cell **medium (50 VUs)** vẫn là bước tiếp theo để khẳng định SLO-1 đúng mức protocol.

---

## Slide assets

PNG biểu đồ cho deck: thư mục [`charts/`](./charts/) — catalog [SLIDE_CHARTS.md](./SLIDE_CHARTS.md).

Tái tạo:

```powershell
cd apps/spark-jobs
uv run --with matplotlib python ../../loadgen/eval/render_slide_charts.py
```

---

## 8. Tái lập

```powershell
# k6 binary local
$k6 = ".\tools\k6\k6.exe"

$runId = "k6-light-" + (Get-Date -Format "yyyyMMddTHHmmss")
$runDir = "docs/experiments/results/$runId"
New-Item -ItemType Directory -Force -Path $runDir | Out-Null

cd apps/spark-jobs
uv run python ../../loadgen/eval/collect_run.py --run-dir "../../$runDir" --label idle
cd ../..

& $k6 run -e BASE_URL=http://localhost:8000 -e INTENSITY=light `
  --summary-export "$runDir/k6-summary.json" loadgen/k6/batch_events.js

Start-Sleep -Seconds 30
cd apps/spark-jobs
uv run python ../../loadgen/eval/collect_run.py --run-dir "../../$runDir" --label post
uv run python ../../loadgen/eval/summarize_run.py --run-dir "../../$runDir"
```

Cài k6: xem [loadgen/k6/README.md](../../loadgen/k6/README.md) (repo cũng có `tools/k6/k6.exe` local, **không commit binary**).
