#!/usr/bin/env python3
"""Layer 5 smoke: read Redis / Influx / MinIO with structured logging (no PII).

Exit 0 if hot path has data (Redis key hit OR Influx rows). Cold list is informational.

Usage (from apps/spark-jobs, reuses project deps):
  uv run python ../../infra/storage/smoke_read.py
"""

from __future__ import annotations

import logging
import os
import sys
import time
from typing import Any

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [smoke_read] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
log = logging.getLogger("smoke_read")

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "16379"))
REDIS_KEY_PATTERN = os.getenv("REDIS_KEY_PATTERN", "page:*:active_users")
REDIS_SAMPLE_KEY = os.getenv("REDIS_SAMPLE_KEY", "page:product_list:active_users")

INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8087")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "clickstream-dev-token")
INFLUX_ORG = os.getenv("INFLUX_ORG", "clickstream")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "heatmap")
INFLUX_LIMIT = int(os.getenv("INFLUX_LIMIT", "5"))

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "localhost:19000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "clickstream")
MINIO_SECURE = os.getenv("MINIO_SECURE", "false").lower() in ("1", "true", "yes")


def _ms_since(start: float) -> float:
    return (time.perf_counter() - start) * 1000.0


def read_redis() -> dict[str, Any]:
    from redis import Redis

    started = time.perf_counter()
    client = Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        decode_responses=True,
        socket_connect_timeout=5,
    )
    try:
        keys = list(client.scan_iter(match=REDIS_KEY_PATTERN, count=100))
        sample_val = client.get(REDIS_SAMPLE_KEY)
        hit = sample_val is not None or len(keys) > 0
        result = {
            "store": "redis",
            "pattern": REDIS_KEY_PATTERN,
            "key_count": len(keys),
            "sample_key": REDIS_SAMPLE_KEY,
            "sample_hit": sample_val is not None,
            "hit": hit,
            "latency_ms": round(_ms_since(started), 2),
        }
        # Do not log raw values (could be large); only presence + count
        log.info(
            "redis_read hit=%s key_count=%s sample_key=%s sample_hit=%s latency_ms=%s",
            result["hit"],
            result["key_count"],
            result["sample_key"],
            result["sample_hit"],
            result["latency_ms"],
        )
        return result
    finally:
        client.close()


def read_influx() -> dict[str, Any]:
    from influxdb_client import InfluxDBClient

    started = time.perf_counter()
    flux = f'''
from(bucket: "{INFLUX_BUCKET}")
  |> range(start: -7d)
  |> filter(fn: (r) => r._measurement == "heatmap_bins")
  |> limit(n: {INFLUX_LIMIT})
'''
    client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
    try:
        tables = client.query_api().query(flux, org=INFLUX_ORG)
        row_count = sum(len(t.records) for t in tables)
        result = {
            "store": "influx",
            "measurement": "heatmap_bins",
            "bucket": INFLUX_BUCKET,
            "row_count": row_count,
            "hit": row_count > 0,
            "latency_ms": round(_ms_since(started), 2),
        }
        log.info(
            "influx_read hit=%s measurement=%s row_count=%s latency_ms=%s",
            result["hit"],
            result["measurement"],
            result["row_count"],
            result["latency_ms"],
        )
        return result
    finally:
        client.close()


def read_minio() -> dict[str, Any]:
    from minio import Minio

    started = time.perf_counter()
    client = Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=MINIO_SECURE,
    )

    def _list_prefix(prefix: str) -> tuple[int, list[str]]:
        objects = list(client.list_objects(MINIO_BUCKET, prefix=prefix, recursive=True))
        names = [o.object_name for o in objects if o.object_name]
        samples = [n for n in names if not n.endswith(".keep")][:3]
        return len(names), samples

    raw_count, raw_samples = _list_prefix("raw/")
    agg_count, agg_samples = _list_prefix("agg/")
    result = {
        "store": "minio",
        "bucket": MINIO_BUCKET,
        "raw_object_count": raw_count,
        "agg_object_count": agg_count,
        "raw_sample_keys": raw_samples,
        "agg_sample_keys": agg_samples,
        "hit": raw_count > 0 or agg_count > 0,
        "latency_ms": round(_ms_since(started), 2),
    }
    log.info(
        "minio_read hit=%s raw_count=%s agg_count=%s raw_samples=%s agg_samples=%s latency_ms=%s",
        result["hit"],
        result["raw_object_count"],
        result["agg_object_count"],
        result["raw_sample_keys"],
        result["agg_sample_keys"],
        result["latency_ms"],
    )
    return result


def main() -> int:
    log.info(
        "smoke_start redis=%s:%s influx=%s minio=%s",
        REDIS_HOST,
        REDIS_PORT,
        INFLUX_URL,
        MINIO_ENDPOINT,
    )
    errors: list[str] = []
    redis_result: dict[str, Any] | None = None
    influx_result: dict[str, Any] | None = None
    minio_result: dict[str, Any] | None = None

    try:
        redis_result = read_redis()
    except Exception as exc:
        log.exception("redis_read_fail")
        errors.append(f"redis:{type(exc).__name__}")

    try:
        influx_result = read_influx()
    except Exception as exc:
        log.exception("influx_read_fail")
        errors.append(f"influx:{type(exc).__name__}")

    try:
        minio_result = read_minio()
    except Exception as exc:
        log.exception("minio_read_fail")
        errors.append(f"minio:{type(exc).__name__}")

    hot_hit = bool(
        (redis_result and redis_result.get("hit"))
        or (influx_result and influx_result.get("hit"))
    )
    log.info(
        "smoke_done hot_hit=%s redis_hit=%s influx_hit=%s minio_hit=%s errors=%s",
        hot_hit,
        bool(redis_result and redis_result.get("hit")),
        bool(influx_result and influx_result.get("hit")),
        bool(minio_result and minio_result.get("hit")),
        errors or "none",
    )

    if hot_hit:
        return 0
    log.error("smoke_fail no hot-path data (Redis miss and Influx empty)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
