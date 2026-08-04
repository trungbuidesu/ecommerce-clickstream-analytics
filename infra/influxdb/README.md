# InfluxDB (Layer 5 – Hot Path heatmap)

## Local

| | |
|---|---|
| URL | `http://localhost:8087` |
| Org | `clickstream` |
| Bucket | `heatmap` |
| Token | `clickstream-dev-token` (demo only) |
| Retention | **7 days** (`DOCKER_INFLUXDB_INIT_RETENTION=7d`) — chốt Layer 5 |

## Measurement contract (chốt)

```text
measurement: heatmap_bins
tags:        page_type, bin_x, bin_y
field:       count (int)
```

Writer: Spark Layer 4.  
Reader (Layer 6): Grafana Flux/SQL heatmap panels.
