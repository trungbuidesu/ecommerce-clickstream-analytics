# k6 loadgen (API stress)

Stress **Ingestion API** trực tiếp (`POST /v1/events/batch`), bỏ qua browser. Payload có `mouse_move` / `click` + tọa độ để Spark heatmap có việc; `page_type` mặc định `product_detail` (FOMO).

Protocol: [docs/EXPERIMENT_DESIGN.md](../../docs/EXPERIMENT_DESIGN.md).

## Local binary (Windows)

Repo có thể dùng portable binary:

```powershell
.\tools\k6\k6.exe version
```

Thư mục `tools/` **gitignore** — tải từ [k6 releases](https://github.com/grafana/k6/releases) nếu thiếu:

`k6-v0.54.0-windows-amd64.zip` → giải nén `k6.exe` vào `tools/k6/`.

## Intensities

| `INTENSITY` | VUs | Ghi chú |
|---|---|---|
| `light` | 10 | Smoke / dry-run |
| `medium` | 50 | SLO error% &lt; 1% |
| `heavy` | 100 | Saturation; không bắt buộc pass SLO-1 |

## Run

Từ `loadgen/k6`:

```powershell
$runId = "k6-medium-" + (Get-Date -Format "yyyyMMddTHHmmss")
$dir = "../../docs/experiments/results/$runId"
New-Item -ItemType Directory -Force -Path $dir | Out-Null

k6 run `
  -e BASE_URL=http://localhost:8000 `
  -e INTENSITY=medium `
  -e PAGE_TYPE=product_detail `
  --summary-export "$dir/k6-summary.json" `
  batch_events.js
```

Bash:

```bash
RUN_ID="k6-medium-$(date -u +%Y%m%dT%H%M%SZ)"
DIR="../../docs/experiments/results/${RUN_ID}"
mkdir -p "$DIR"
k6 run \
  -e BASE_URL=http://localhost:8000 \
  -e INTENSITY=medium \
  -e PAGE_TYPE=product_detail \
  --summary-export "${DIR}/k6-summary.json" \
  batch_events.js
```

Smoke 1 VU nhanh (override stages không dùng; dùng intensity light là đủ cho demo ngắn).

## Env

| Biến | Default | Ý nghĩa |
|---|---|---|
| `BASE_URL` | `http://localhost:8000` | Ingestion origin |
| `INTENSITY` | `light` | `light` \| `medium` \| `heavy` |
| `PAGE_TYPE` | `product_detail` | Gắn FOMO Redis key |

## After run

```powershell
cd ../eval
# from apps/spark-jobs for deps — see loadgen/eval/README.md
```

Thu thập sink metrics: [../eval/README.md](../eval/README.md).
