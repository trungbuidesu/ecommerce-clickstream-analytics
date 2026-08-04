# Prometheus (container metrics scrape)

Scrapes **cAdvisor** and **docker-stats-exporter** for container CPU/RAM. Not used for clickstream business metrics (those stay in InfluxDB).

| Item | Value |
|---|---|
| UI / API | http://localhost:19090 |
| Config | [`prometheus.yml`](./prometheus.yml) |
| Scrape | `cadvisor:8080` + `docker-stats-exporter:9487` every 15s |
| Retention | 7d (Compose command) |

## Docker Desktop note

On Docker Desktop (containerd storage), **cAdvisor** often cannot enumerate per-container series (`overlayfs` layerdb missing). Grafana dashboard **Containers** therefore uses metrics from **docker-stats-exporter** (`dockerstats_*`), which reads the Docker Stats API (same source as `docker stats`).

Grafana: `uid=clickstream-containers` / datasource `prometheus-local`.

See: [infra/cadvisor/README.md](../cadvisor/README.md), [infra/grafana/README.md](../grafana/README.md).
