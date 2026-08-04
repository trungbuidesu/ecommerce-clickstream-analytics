#!/usr/bin/env python3
"""Layer 6 ML PoC: read MinIO Parquet (raw/ + agg/) with mandatory logging.

No training — schema + row counts + sample summary only. No PII dumps.

Usage (from apps/spark-jobs):
  uv sync --extra ml   # or: uv add --dev pyarrow then
  uv run python batch/read_minio_parquet.py
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import time
from typing import Any

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [ml_read] %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
log = logging.getLogger("ml_read")

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "localhost:19000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "clickstream")
MINIO_SECURE = os.getenv("MINIO_SECURE", "false").lower() in ("1", "true", "yes")


def _ms_since(started: float) -> float:
    return (time.perf_counter() - started) * 1000.0


def _list_parquet(client: Any, prefix: str) -> list[str]:
    objects = client.list_objects(MINIO_BUCKET, prefix=prefix, recursive=True)
    return [
        o.object_name
        for o in objects
        if o.object_name and o.object_name.endswith(".parquet")
    ]


def _read_sample(client: Any, object_name: str) -> dict[str, Any]:
    import pyarrow.parquet as pq

    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="ml-parquet-") as tmp:
        local_path = os.path.join(tmp, "sample.parquet")
        client.fget_object(MINIO_BUCKET, object_name, local_path)
        table = pq.read_table(local_path)
        result = {
            "object": object_name,
            "rows": table.num_rows,
            "columns": table.column_names,
            "latency_ms": round(_ms_since(started), 2),
        }
        log.info(
            "parquet_read object=%s rows=%s columns=%s latency_ms=%s",
            result["object"],
            result["rows"],
            result["columns"],
            result["latency_ms"],
        )
        return result


def main() -> int:
    from minio import Minio

    log.info(
        "ml_read_start endpoint=%s bucket=%s",
        MINIO_ENDPOINT,
        MINIO_BUCKET,
    )
    started = time.perf_counter()
    client = Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=MINIO_SECURE,
    )

    try:
        raw_files = _list_parquet(client, "raw/")
        agg_files = _list_parquet(client, "agg/")
    except Exception:
        log.exception("minio_list_fail")
        return 1

    log.info(
        "minio_list raw_parquet=%s agg_parquet=%s",
        len(raw_files),
        len(agg_files),
    )

    samples: list[dict[str, Any]] = []
    for name in [*agg_files[:1], *raw_files[:1]]:
        try:
            samples.append(_read_sample(client, name))
        except Exception:
            log.exception("parquet_read_fail object=%s", name)
            return 1

    if not samples:
        log.error("ml_read_fail no parquet objects under raw/ or agg/")
        return 1

    log.info(
        "ml_read_done samples=%s total_latency_ms=%.2f",
        len(samples),
        _ms_since(started),
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
