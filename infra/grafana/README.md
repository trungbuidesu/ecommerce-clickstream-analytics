# Grafana (Layer 6 – Heatmap + Containers)

## Local

| | |
|---|---|
| URL | http://localhost:13000 |
| User / password | `admin` / `admin` |
| Anonymous | Viewer enabled (demo) |

## Datasources (provisioned)

| Name | UID | Type | Use |
|---|---|---|---|
| `InfluxDB-Clickstream` | `influx-clickstream` | InfluxDB Flux | Clickstream heatmap (default) |
| `Prometheus` | `prometheus-local` | Prometheus | Container CPU/RAM |

Influx (in-compose): `http://influxdb:8086` — org/bucket/token `clickstream` / `heatmap` / `clickstream-dev-token`.

Prometheus (in-compose): `http://prometheus:9090` — scrapes cAdvisor.

**Clickstream metrics** (Influx/`heatmap_bins`) ≠ **container metrics** (cAdvisor → Prometheus).

## Dashboards

### Heatmap (`uid: clickstream-heatmap`)

Refresh 5s — business clickstream:

- **Events (15m):** total of `heatmap_bins.count`
- **By page type:** bars by `page_type`
- **Bins:** table `page_type`, `bin_x`, `bin_y`, `count`

URL: http://localhost:13000/d/clickstream-heatmap/heatmap

### Containers (`uid: containers`)

Refresh 15s — infra (Prometheus):

- **Container memory** — `dockerstats_memory_usage_bytes{name=~"clickstream-.*"}`
- **Container CPU %** — `dockerstats_cpu_usage_ratio{name=~"clickstream-.*"}`

Source on Docker Desktop: **docker-stats-exporter** (Docker Stats API). cAdvisor is still scraped but often lacks per-container names on Desktop — see [infra/cadvisor/README.md](../cadvisor/README.md).

URL: http://localhost:13000/d/containers/containers

Dashboards are provisioned at **General** (root) — no `Clickstream` folder.

See: [infra/prometheus/README.md](../prometheus/README.md), [infra/cadvisor/README.md](../cadvisor/README.md).
