# Experiment run: `dryrun-idle-collect`

| Field | Value |
|---|---|
| `run_id` | `dryrun-idle-collect` |
| UTC | 2026-08-04T22:26Z (post collect) |
| git SHA | `4614a63` |
| Host OS / RAM | Windows / compose demo |
| `workload_kind` | `api_stress` (20× POST `/v1/events/batch` via PowerShell; **k6 not installed on PATH**) |
| `intensity` | light-equivalent (manual smoke, not full VU matrix) |
| Dirty state? | yes (existing MinIO objects before run) |

## SLO checklist

| ID | Result | Notes |
|---|---|---|
| SLO-1 error% &lt; 1% (medium) | n/a | k6 not run; HTTP posts all succeeded |
| SLO-2 FOMO `active_users > 0` ≤ 60s | **pass** | idle `0` → post `20` within ~25s wait |
| SLO-3 no Spark OOM/restart (medium) | **pass** (smoke) | container Up; `sink_fail_lines=0` |
| SLO-4 MinIO cold path alive | **pass** | raw 65→66, agg 55→56 |

## Loadgen (k6)

_k6 not on PATH during dry-run. Install per [loadgen/k6/README.md](../../../loadgen/k6/README.md) for full medium cell._

## Collect snapshots

| Label | Redis / FOMO | Influx count_15m | MinIO |
|---|---|---|---|
| idle | keys=0 fomo=0 | 0 | raw=65 agg=55 |
| post | keys=1 fomo=20 | 1 | raw=66 agg=56 |

## Notes

- Dry-run validates `collect_run.py` + `summarize_run.py` against live Compose.
- SLO demo thresholds in [EXPERIMENT_DESIGN.md](../../EXPERIMENT_DESIGN.md) **unchanged** after this smoke (60s FOMO budget remains appropriate).
- Raw `metrics-*.json` gitignored; this summary is the committed sample.
