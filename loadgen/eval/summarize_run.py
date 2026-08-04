#!/usr/bin/env python3
"""Summarize a run dir into summary.md (k6 JSON + metrics-* snapshots).

  cd apps/spark-jobs
  uv run python ../../loadgen/eval/summarize_run.py --run-dir ../../docs/experiments/results/<run_id>
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [summarize_run] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
log = logging.getLogger("summarize_run")


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        log.warning("json_invalid path=%s", path)
        return None


def _metric_values(metric: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize k6 summary metric (legacy nested `values` or flat v0.54+)."""
    if not metric:
        return {}
    nested = metric.get("values")
    if isinstance(nested, dict):
        return nested
    return metric


def _k6_section(summary: dict[str, Any] | None) -> list[str]:
    if not summary:
        return [
            "## Loadgen (k6)",
            "",
            "_k6-summary.json missing (install k6 and re-run with `--summary-export`)._",
            "",
        ]
    metrics = summary.get("metrics") or {}
    http_failed = _metric_values(metrics.get("http_req_failed"))
    http_dur = _metric_values(metrics.get("http_req_duration"))
    http_reqs = _metric_values(metrics.get("http_reqs"))
    fail_rate = http_failed.get("rate", http_failed.get("value", "n/a"))
    lines = [
        "## Loadgen (k6)",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| http_reqs count | {http_reqs.get('count', 'n/a')} |",
        f"| http_reqs rate | {http_reqs.get('rate', 'n/a')} |",
        f"| http_req_failed rate | {fail_rate} |",
        f"| latency p50 (ms) | {http_dur.get('med', http_dur.get('p(50)', 'n/a'))} |",
        f"| latency p95 (ms) | {http_dur.get('p(95)', 'n/a')} |",
        f"| latency p99 (ms) | {http_dur.get('p(99)', 'n/a')} |",
        "",
    ]
    return lines


def _snapshot_row(label: str, snap: dict[str, Any] | None) -> str:
    if not snap:
        return f"| {label} | n/a | n/a | n/a | n/a |"
    redis = snap.get("redis") or {}
    influx = snap.get("influx") or {}
    minio = snap.get("minio") or {}
    fomo = snap.get("fomo") or {}
    return (
        f"| {label} | "
        f"keys={redis.get('key_count', 'n/a')} fomo={fomo.get('active_users', 'n/a')} | "
        f"{influx.get('count_points_15m', 'n/a')} | "
        f"raw={minio.get('raw_objects', 'n/a')} agg={minio.get('agg_objects', 'n/a')} |"
    )


def _prom_peaks(snap: dict[str, Any] | None) -> list[str]:
    if not snap:
        return ["_(no prometheus snapshot)_", ""]
    series = (snap.get("prometheus") or {}).get("series") or {}
    lines = ["## Ops (Prometheus dockerstats, post snapshot)", ""]
    for kind, rows in series.items():
        lines.append(f"### {kind}")
        lines.append("")
        lines.append("| container | value |")
        lines.append("|---|---|")
        for row in sorted(rows, key=lambda r: r.get("name") or ""):
            lines.append(f"| {row.get('name')} | {row.get('value')} |")
        lines.append("")
    return lines


def build_markdown(run_dir: Path) -> str:
    run_id = run_dir.name
    idle = _load_json(run_dir / "metrics-idle.json")
    post = _load_json(run_dir / "metrics-post.json")
    k6 = _load_json(run_dir / "k6-summary.json")

    git_sha = (post or idle or {}).get("git_sha") or "n/a"
    collected = (post or idle or {}).get("collected_at") or "n/a"

    lines: list[str] = [
        f"# Experiment run: `{run_id}`",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| `run_id` | `{run_id}` |",
        f"| collected_at (post/idle) | {collected} |",
        f"| git SHA | {git_sha} |",
        "| `workload_kind` | _(fill)_ |",
        "| `intensity` | _(fill)_ |",
        "",
        "## SLO checklist",
        "",
        "| ID | Result | Notes |",
        "|---|---|---|",
        "| SLO-1 error% < 1% (medium) | _(fill)_ | |",
        "| SLO-2 FOMO active_users > 0 ≤ 60s | _(fill)_ | |",
        "| SLO-3 no Spark OOM/restart (medium) | _(fill)_ | |",
        "| SLO-4 MinIO cold path alive | _(fill)_ | |",
        "",
    ]
    lines.extend(_k6_section(k6))
    lines.extend(
        [
            "## Collect snapshots",
            "",
            "| Label | Redis / FOMO | Influx count_15m | MinIO |",
            "|---|---|---|---|",
            _snapshot_row("idle", idle),
            _snapshot_row("post", post),
            "",
        ]
    )
    lines.extend(_prom_peaks(post))
    spark = (post or {}).get("spark_logs") or {}
    lines.extend(
        [
            "## Spark log hint (post)",
            "",
            f"- sink_ok_lines: {spark.get('sink_ok_lines', 'n/a')}",
            f"- sink_fail_lines: {spark.get('sink_fail_lines', 'n/a')}",
            f"- agg_batch_done: {spark.get('agg_batch_done', 'n/a')}",
            "",
            "## Notes",
            "",
            "- Auto-generated by `summarize_run.py`. Fill SLO and workload fields manually.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize experiment run directory")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument(
        "--out",
        default=None,
        help="Output markdown path (default: <run-dir>/summary.md)",
    )
    args = parser.parse_args()
    run_dir = Path(args.run_dir)
    if not run_dir.is_dir():
        log.error("run_dir_missing path=%s", run_dir)
        return 1
    out = Path(args.out) if args.out else run_dir / "summary.md"
    text = build_markdown(run_dir)
    out.write_text(text, encoding="utf-8")
    log.info("wrote path=%s", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
