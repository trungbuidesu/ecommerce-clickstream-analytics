# cAdvisor (container metrics)

Exports Docker/cgroup metrics for Prometheus (job `cadvisor`).

| Item | Value |
|---|---|
| Metrics UI | http://localhost:18080 |
| Scrape target (in-compose) | `cadvisor:8080` |
| Compose service | `cadvisor` → `clickstream-cadvisor` |

## Caveats (Windows Docker Desktop)

- Metrics are for **Linux containers inside the Docker/WSL2 VM**, not Windows host processes (Chrome, Vite, local Python).
- Privileged mounts — **local demo only**.
- With Desktop **containerd** image store, cAdvisor often fails to resolve per-container handlers (`failed to identify the read-write layer ID` / empty `/api/v1.3/docker`). You still get host/cgroup roots (`id="/docker"`), but **not** named `clickstream-*` series.
- For per-container RAM/CPU on Desktop, Compose also runs **`docker-stats-exporter`** (`:19487`) — Grafana **Containers** panels query `dockerstats_*`.

See: [infra/prometheus/README.md](../prometheus/README.md), [docs/GETTING_STARTED.md](../../docs/GETTING_STARTED.md).
