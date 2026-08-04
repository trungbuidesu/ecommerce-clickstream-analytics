#!/usr/bin/env python3
"""Collect experiment metrics snapshot (no PII / raw coordinates).

Reuse deps from apps/spark-jobs:

  cd apps/spark-jobs
  uv run python ../../loadgen/eval/collect_run.py --run-dir ../../docs/experiments/results/<run_id> --label post
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [collect_run] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
log = logging.getLogger("collect_run")

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "16379"))
REDIS_KEY_PATTERN = os.getenv("REDIS_KEY_PATTERN", "page:*:active_users")

INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8087")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "clickstream-dev-token")
INFLUX_ORG = os.getenv("INFLUX_ORG", "clickstream")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "heatmap")

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "localhost:19000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "clickstream")
MINIO_SECURE = os.getenv("MINIO_SECURE", "false").lower() in ("1", "true", "yes")

FOMO_URL = os.getenv("FOMO_URL", "http://localhost:18000")
PROM_URL = os.getenv("PROM_URL", "http://localhost:19090")
INGESTION_URL = os.getenv("INGESTION_URL", "http://localhost:8000")


def _ms_since(start: float) -> float:
    return (time.perf_counter() - start) * 1000.0


def _http_json(url: str, timeout: float = 5.0) -> tuple[int | None, Any]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return resp.status, json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        return exc.code, None
    except Exception as exc:  # noqa: BLE001 — snapshot best-effort
        log.warning("http_fail url=%s err=%s", url, type(exc).__name__)
        return None, None


def collect_redis() -> dict[str, Any]:
    from redis import Redis

    started = time.perf_counter()
    client = Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        decode_responses=True,
        socket_connect_timeout=5,
    )
    try:
        keys = sorted(client.scan_iter(match=REDIS_KEY_PATTERN, count=100))
        values: dict[str, int] = {}
        for key in keys[:20]:
            raw = client.get(key)
            try:
                values[key] = int(raw) if raw is not None else 0
            except (TypeError, ValueError):
                values[key] = -1
        return {
            "ok": True,
            "key_count": len(keys),
            "keys_sample": values,
            "latency_ms": round(_ms_since(started), 2),
        }
    except Exception as exc:  # noqa: BLE001
        log.warning("redis_fail err=%s", type(exc).__name__)
        return {"ok": False, "error": type(exc).__name__, "latency_ms": round(_ms_since(started), 2)}
    finally:
        client.close()


def collect_influx() -> dict[str, Any]:
    from influxdb_client import InfluxDBClient

    started = time.perf_counter()
    flux = f'''
from(bucket: "{INFLUX_BUCKET}")
  |> range(start: -15m)
  |> filter(fn: (r) => r._measurement == "heatmap_bins")
  |> filter(fn: (r) => r._field == "count")
  |> count()
'''
    client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
    try:
        tables = client.query_api().query(flux, org=INFLUX_ORG)
        total = 0
        for table in tables:
            for record in table.records:
                val = record.get_value()
                if isinstance(val, (int, float)):
                    total += int(val)
        return {
            "ok": True,
            "measurement": "heatmap_bins",
            "count_points_15m": total,
            "hit": total > 0,
            "latency_ms": round(_ms_since(started), 2),
        }
    except Exception as exc:  # noqa: BLE001
        log.warning("influx_fail err=%s", type(exc).__name__)
        return {"ok": False, "error": type(exc).__name__, "latency_ms": round(_ms_since(started), 2)}
    finally:
        client.close()


def collect_minio() -> dict[str, Any]:
    from minio import Minio

    started = time.perf_counter()
    client = Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=MINIO_SECURE,
    )
    try:
        if not client.bucket_exists(MINIO_BUCKET):
            return {
                "ok": True,
                "bucket": MINIO_BUCKET,
                "raw_objects": 0,
                "agg_objects": 0,
                "latency_ms": round(_ms_since(started), 2),
            }

        def count_prefix(prefix: str) -> tuple[int, int]:
            n = 0
            size = 0
            for obj in client.list_objects(MINIO_BUCKET, prefix=prefix, recursive=True):
                n += 1
                size += int(obj.size or 0)
            return n, size

        raw_n, raw_sz = count_prefix("raw/")
        agg_n, agg_sz = count_prefix("agg/")
        return {
            "ok": True,
            "bucket": MINIO_BUCKET,
            "raw_objects": raw_n,
            "raw_bytes": raw_sz,
            "agg_objects": agg_n,
            "agg_bytes": agg_sz,
            "latency_ms": round(_ms_since(started), 2),
        }
    except Exception as exc:  # noqa: BLE001
        log.warning("minio_fail err=%s", type(exc).__name__)
        return {"ok": False, "error": type(exc).__name__, "latency_ms": round(_ms_since(started), 2)}


def collect_fomo(page_type: str = "product_detail") -> dict[str, Any]:
    started = time.perf_counter()
    q = urllib.parse.urlencode({"page_type": page_type})
    status, body = _http_json(f"{FOMO_URL}/v1/fomo/active-users?{q}")
    active = None
    if isinstance(body, dict) and "active_users" in body:
        try:
            active = int(body["active_users"])
        except (TypeError, ValueError):
            active = None
    return {
        "ok": status == 200,
        "http_status": status,
        "page_type": page_type,
        "active_users": active,
        "latency_ms": round(_ms_since(started), 2),
    }


def collect_ingestion_health() -> dict[str, Any]:
    started = time.perf_counter()
    status, _ = _http_json(f"{INGESTION_URL}/health")
    return {
        "ok": status == 200,
        "http_status": status,
        "latency_ms": round(_ms_since(started), 2),
    }


def collect_prometheus() -> dict[str, Any]:
    started = time.perf_counter()
    queries = {
        "cpu_ratio": 'dockerstats_cpu_usage_ratio{name=~"clickstream-.*"}',
        "mem_bytes": 'dockerstats_memory_usage_bytes{name=~"clickstream-.*"}',
    }
    series: dict[str, list[dict[str, Any]]] = {}
    for name, expr in queries.items():
        url = (
            f"{PROM_URL}/api/v1/query?"
            + urllib.parse.urlencode({"query": expr})
        )
        status, body = _http_json(url, timeout=8.0)
        rows: list[dict[str, Any]] = []
        if status == 200 and isinstance(body, dict):
            for item in body.get("data", {}).get("result", []):
                metric = item.get("metric") or {}
                value = item.get("value") or [None, None]
                rows.append(
                    {
                        "name": metric.get("name") or metric.get("container") or "unknown",
                        "value": float(value[1]) if value[1] is not None else None,
                    }
                )
        series[name] = rows
    return {
        "ok": True,
        "series": series,
        "latency_ms": round(_ms_since(started), 2),
    }


def collect_redpanda_topic() -> dict[str, Any]:
    """Best-effort: docker compose exec rpk topic describe."""
    started = time.perf_counter()
    cmd = [
        "docker",
        "compose",
        "exec",
        "-T",
        "redpanda",
        "rpk",
        "topic",
        "describe",
        "clickstream.raw-events",
        "--brokers",
        "redpanda:9092",
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        out = (proc.stdout or "")[:2000]
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout_excerpt": out,
            "latency_ms": round(_ms_since(started), 2),
        }
    except Exception as exc:  # noqa: BLE001
        log.warning("redpanda_rpk_fail err=%s", type(exc).__name__)
        return {
            "ok": False,
            "error": type(exc).__name__,
            "latency_ms": round(_ms_since(started), 2),
        }


def collect_spark_log_hint() -> dict[str, Any]:
    started = time.perf_counter()
    cmd = [
        "docker",
        "compose",
        "logs",
        "--tail",
        "80",
        "spark-clickstream",
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        text = proc.stdout or ""
        sink_ok = sum(
            1
            for line in text.splitlines()
            if "sink_" in line and "_ok" in line and "_fail" not in line
        )
        sink_fail = sum(1 for line in text.splitlines() if "sink_" in line and "_fail" in line)
        return {
            "ok": proc.returncode == 0,
            "sink_ok_lines": sink_ok,
            "sink_fail_lines": sink_fail,
            "agg_batch_done": text.count("agg_batch_done"),
            "latency_ms": round(_ms_since(started), 2),
        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": type(exc).__name__, "latency_ms": round(_ms_since(started), 2)}


def git_sha() -> str | None:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0:
            return (proc.stdout or "").strip() or None
    except Exception:  # noqa: BLE001
        return None
    return None


def collect_all(label: str) -> dict[str, Any]:
    snapshot = {
        "collected_at": datetime.now(UTC).isoformat(),
        "label": label,
        "git_sha": git_sha(),
        "ingestion_health": collect_ingestion_health(),
        "fomo": collect_fomo(),
        "redis": collect_redis(),
        "influx": collect_influx(),
        "minio": collect_minio(),
        "prometheus": collect_prometheus(),
        "redpanda": collect_redpanda_topic(),
        "spark_logs": collect_spark_log_hint(),
    }
    log.info(
        "snapshot_done label=%s redis_ok=%s influx_ok=%s minio_ok=%s fomo_users=%s",
        label,
        snapshot["redis"].get("ok"),
        snapshot["influx"].get("ok"),
        snapshot["minio"].get("ok"),
        snapshot["fomo"].get("active_users"),
    )
    return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect experiment metrics snapshot")
    parser.add_argument(
        "--run-dir",
        required=True,
        help="Directory for this run (e.g. docs/experiments/results/<run_id>)",
    )
    parser.add_argument(
        "--label",
        default="post",
        help="Snapshot label: idle | post | custom",
    )
    args = parser.parse_args()
    run_dir = Path(args.run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    snapshot = collect_all(args.label)
    out_path = run_dir / f"metrics-{args.label}.json"
    out_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    log.info("wrote path=%s", out_path)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
