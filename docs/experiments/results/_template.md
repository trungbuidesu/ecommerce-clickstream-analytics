# Experiment run: `<run_id>`

| Field | Value |
|---|---|
| `run_id` | |
| UTC start / end | |
| git SHA | |
| Host OS / RAM | |
| `workload_kind` | `realistic` \| `api_stress` |
| `intensity` | `light` \| `medium` \| `heavy` |
| Dirty state? | yes / no (note) |

## SLO checklist

| ID | Result | Notes |
|---|---|---|
| SLO-1 error% &lt; 1% (medium) | pass / fail / n/a | |
| SLO-2 FOMO `active_users > 0` ≤ 60s | pass / fail / n/a | |
| SLO-3 no Spark OOM/restart (medium) | pass / fail / n/a | |
| SLO-4 MinIO cold path alive | pass / fail / n/a | |

## Loadgen

| Metric | Value |
|---|---|
| Tool | Playwright / k6 |
| Config | workers= / VUs= |
| Duration / repeats | |
| Pass rate / HTTP error% | |
| Throughput (req/s or sessions) | |
| Latency p50 / p95 / p99 | |

## Collect snapshots

Attach or paste key fields from `metrics.json` (`idle` vs `post`):

| Store | Idle | Post |
|---|---|---|
| Redis key_count / FOMO active_users | | |
| Influx recent row_count | | |
| MinIO raw_count / agg_count | | |
| Prometheus CPU/RAM peaks (spark, redpanda, …) | | |

## Notes

-
