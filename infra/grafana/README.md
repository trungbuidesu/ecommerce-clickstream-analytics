# Grafana (Layer 6 – Heatmap)

## Local

| | |
|---|---|
| URL | http://localhost:13000 |
| User / password | `admin` / `admin` |
| Anonymous | Viewer enabled (demo) |

## Datasource (provisioned)

- Name: `InfluxDB-Clickstream`
- URL (in-compose): `http://influxdb:8086`
- Org / bucket / token: `clickstream` / `heatmap` / `clickstream-dev-token`
- Query language: **Flux**

## Dashboard

**Heatmap** (`uid: clickstream-heatmap`) — refresh 5s:

- **Events (15m):** single total of `heatmap_bins.count`
- **By page type:** bars by `page_type` (legend = page type only)
- **Bins:** table `page_type`, `bin_x`, `bin_y`, `count`

Measurement contract (L5): `heatmap_bins` tags `page_type,bin_x,bin_y` field `count`.

URL: http://localhost:13000/d/clickstream-heatmap/heatmap
