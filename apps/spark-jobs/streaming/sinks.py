"""Sinks Redis / InfluxDB / MinIO cho foreachBatch (không dump PII)."""

from __future__ import annotations

import os
import tempfile
from datetime import datetime, timezone
from typing import Any

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from minio import Minio
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from redis import Redis

from streaming.config import Settings
from streaming.logging_setup import get_logger

logger = get_logger("spark-jobs.sinks")
UTC = timezone.utc


def _redis_client(settings: Settings) -> Redis:
    return Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        decode_responses=True,
        socket_connect_timeout=5,
    )


def write_redis_active_users(agg_df: DataFrame, settings: Settings) -> int:
    """Ghi approx active users theo page_type vào Redis (TTL demo).

    Key: page:{page_type}:active_users
    Gộp active_sessions theo page_type trong batch (max).
    """
    if agg_df.rdd.isEmpty():
        return 0

    rows = (
        agg_df.groupBy("page_type")
        .agg(F.max("active_sessions").alias("active_sessions"))
        .collect()
    )
    client = _redis_client(settings)
    written = 0
    try:
        for row in rows:
            page_type = row["page_type"] or "unknown"
            value = int(row["active_sessions"] or 0)
            key = f"page:{page_type}:active_users"
            client.set(key, value, ex=settings.redis_ttl_sec)
            written += 1
        logger.info("sink_redis_ok written_keys=%s", written)
    except Exception:
        logger.exception("sink_redis_fail")
        raise
    finally:
        client.close()
    return written


def write_influx_heatmap(agg_df: DataFrame, settings: Settings) -> int:
    """Ghi điểm heatmap_bins (page_type, bin_x, bin_y, count) vào InfluxDB."""
    if agg_df.rdd.isEmpty():
        return 0

    rows = agg_df.collect()
    client = InfluxDBClient(
        url=settings.influx_url,
        token=settings.influx_token,
        org=settings.influx_org,
    )
    write_api = client.write_api(write_options=SYNCHRONOUS)
    points: list[Point] = []
    try:
        for row in rows:
            ts = row["window_end"] or row["window_start"] or datetime.now(UTC)
            point = (
                Point("heatmap_bins")
                .tag("page_type", str(row["page_type"] or "unknown"))
                .tag("bin_x", str(int(row["bin_x"])))
                .tag("bin_y", str(int(row["bin_y"])))
                .field("count", int(row["count"]))
                .time(ts, WritePrecision.NS)
            )
            points.append(point)
        if points:
            write_api.write(bucket=settings.influx_bucket, record=points)
        logger.info("sink_influx_ok points=%s", len(points))
    except Exception:
        logger.exception("sink_influx_fail")
        raise
    finally:
        client.close()
    return len(points)


def _upload_parquet_prefix(
    out_df: DataFrame,
    settings: Settings,
    prefix: str,
    tmp_label: str,
) -> tuple[int, int]:
    """Write coalesce(1) Parquet locally then upload objects under prefix."""
    count = out_df.count()
    with tempfile.TemporaryDirectory(prefix=tmp_label) as tmp:
        local_path = f"{tmp}/part"
        out_df.coalesce(1).write.mode("overwrite").parquet(local_path)

        client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
        if not client.bucket_exists(settings.minio_bucket):
            client.make_bucket(settings.minio_bucket)

        uploaded = 0
        for name in os.listdir(local_path):
            if not name.endswith(".parquet"):
                continue
            file_path = os.path.join(local_path, name)
            object_name = f"{prefix}/{name}"
            client.fput_object(
                settings.minio_bucket,
                object_name,
                file_path,
                content_type="application/octet-stream",
            )
            uploaded += 1
    return count, uploaded


def write_minio_raw_parquet(filtered_df: DataFrame, settings: Settings) -> int:
    """Ghi Parquet filtered events lên MinIO (cold raw/).

    Path: raw/dt=YYYY-MM-DD/hour=HH/part-....parquet
    """
    if filtered_df.rdd.isEmpty():
        return 0

    now = datetime.now(UTC)
    prefix = f"raw/dt={now:%Y-%m-%d}/hour={now:%H}"

    cols = [
        c
        for c in [
            "schema_version",
            "batch_id",
            "session_id",
            "page_type",
            "page_url",
            "event_id",
            "event_type",
            "timestamp",
            "x_percent",
            "y_percent",
            "bin_x",
            "bin_y",
            "track_zone",
            "ingest_timestamp",
        ]
        if c in filtered_df.columns
    ]
    out_df = filtered_df.select(*cols)

    try:
        count, uploaded = _upload_parquet_prefix(
            out_df, settings, prefix, "spark-raw-"
        )
        logger.info(
            "sink_minio_raw_ok rows=%s objects=%s prefix=%s",
            count,
            uploaded,
            prefix,
        )
        return count
    except Exception:
        logger.exception("sink_minio_raw_fail")
        raise


def write_minio_agg_parquet(agg_df: DataFrame, settings: Settings) -> int:
    """Ghi Parquet window aggregates lên MinIO (cold agg/).

    Path: agg/dt=YYYY-MM-DD/hour=HH/part-....parquet
    Columns: page_type, bin_x, bin_y, count (+ window bounds if present).
    """
    if agg_df.rdd.isEmpty():
        return 0

    now = datetime.now(UTC)
    prefix = f"agg/dt={now:%Y-%m-%d}/hour={now:%H}"

    cols = [
        c
        for c in [
            "window_start",
            "window_end",
            "page_type",
            "bin_x",
            "bin_y",
            "count",
            "active_sessions",
        ]
        if c in agg_df.columns
    ]
    out_df = agg_df.select(*cols)

    try:
        count, uploaded = _upload_parquet_prefix(
            out_df, settings, prefix, "spark-agg-"
        )
        logger.info(
            "sink_minio_agg_ok rows=%s objects=%s prefix=%s",
            count,
            uploaded,
            prefix,
        )
        return count
    except Exception:
        logger.exception("sink_minio_agg_fail")
        raise


# Back-compat alias for earlier Layer 4 call sites
write_minio_parquet = write_minio_raw_parquet


def make_agg_foreach_batch(settings: Settings) -> Any:
    """Closure foreachBatch: Redis + Influx + MinIO agg/ Parquet."""

    def _fn(batch_df: DataFrame, batch_id: int) -> None:
        started = datetime.now(UTC)
        rows = batch_df.count()
        logger.info(
            "agg_batch_start batch_id=%s window_rows=%s",
            batch_id,
            rows,
        )
        try:
            write_redis_active_users(batch_df, settings)
            write_influx_heatmap(batch_df, settings)
            write_minio_agg_parquet(batch_df, settings)
            duration_ms = (datetime.now(UTC) - started).total_seconds() * 1000
            logger.info(
                "agg_batch_done batch_id=%s window_rows=%s duration_ms=%.2f",
                batch_id,
                rows,
                duration_ms,
            )
        except Exception:
            logger.exception("agg_batch_fail batch_id=%s", batch_id)
            raise

    return _fn


def make_cold_foreach_batch(settings: Settings) -> Any:
    """Closure foreachBatch cho filtered events → MinIO raw/ Parquet."""

    def _fn(batch_df: DataFrame, batch_id: int) -> None:
        started = datetime.now(UTC)
        rows = batch_df.count()
        logger.info(
            "cold_batch_start batch_id=%s filtered_rows=%s",
            batch_id,
            rows,
        )
        try:
            write_minio_raw_parquet(batch_df, settings)
            duration_ms = (datetime.now(UTC) - started).total_seconds() * 1000
            logger.info(
                "cold_batch_done batch_id=%s filtered_rows=%s duration_ms=%.2f",
                batch_id,
                rows,
                duration_ms,
            )
        except Exception:
            logger.exception("cold_batch_fail batch_id=%s", batch_id)
            raise

    return _fn
