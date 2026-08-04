# Experiment eval scripts

Thu thập snapshot metrics và tóm tắt một run thực nghiệm. Không dump PII / tọa độ thô.

Protocol: [docs/EXPERIMENT_DESIGN.md](../../docs/EXPERIMENT_DESIGN.md).

## Dependencies

Tái dùng deps của `apps/spark-jobs` (`redis`, `influxdb-client`, `minio`):

```powershell
cd apps/spark-jobs
uv sync
```

## Collect

```powershell
$runDir = "../../docs/experiments/results/<run_id>"
New-Item -ItemType Directory -Force -Path $runDir | Out-Null

uv run python ../../loadgen/eval/collect_run.py --run-dir $runDir --label idle
# ... chạy Playwright hoặc k6 ...
uv run python ../../loadgen/eval/collect_run.py --run-dir $runDir --label post
```

Ghi: `metrics-idle.json`, `metrics-post.json`.

Nguồn: Redis, Influx (15m), MinIO counts, FOMO API, Ingestion `/health`, Prometheus `dockerstats_*`, best-effort `rpk topic describe` + Spark log hints.

## Summarize

```powershell
uv run python ../../loadgen/eval/summarize_run.py --run-dir $runDir
```

Ghi `summary.md` (điền SLO / intensity thủ công). Template gốc: [docs/experiments/results/_template.md](../../docs/experiments/results/_template.md).

## Slide charts (PNG)

Từ run k6 light (hoặc `--run-dir` khác có JSON/fallback):

```powershell
cd apps/spark-jobs
uv run --with matplotlib python ../../loadgen/eval/render_slide_charts.py
```

Output: `docs/experiments/results/<run_id>/charts/*.png` + xem [SLIDE_CHARTS.md](../../docs/experiments/results/k6-light-20260805T053539/SLIDE_CHARTS.md).

| Biến | Default |
|---|---|
| `REDIS_HOST` / `REDIS_PORT` | `localhost` / `16379` |
| `INFLUX_URL` / token / org / bucket | demo Influx |
| `MINIO_ENDPOINT` / keys / bucket | demo MinIO |
| `FOMO_URL` | `http://localhost:18000` |
| `PROM_URL` | `http://localhost:19090` |
| `INGESTION_URL` | `http://localhost:8000` |
