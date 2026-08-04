"""Đọc settings Layer 4 từ môi trường."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Thiết lập runtime cho job clickstream."""

    bootstrap_servers: str
    kafka_topic: str
    kafka_starting_offsets: str
    spark_master: str
    checkpoint_path: str
    window_duration: str
    watermark_delay: str
    bin_size: int
    redis_host: str
    redis_port: int
    redis_ttl_sec: int
    influx_url: str
    influx_token: str
    influx_org: str
    influx_bucket: str
    minio_endpoint: str
    minio_access_key: str
    minio_secret_key: str
    minio_bucket: str
    minio_secure: bool
    spark_packages: str


def load_settings() -> Settings:
    """Load `.env` rồi map biến môi trường sang Settings."""
    load_dotenv()
    return Settings(
        bootstrap_servers=os.getenv("REDPANDA_BOOTSTRAP_SERVERS", "localhost:19092"),
        kafka_topic=os.getenv("KAFKA_TOPIC", "clickstream.raw-events"),
        kafka_starting_offsets=os.getenv("KAFKA_STARTING_OFFSETS", "earliest"),
        spark_master=os.getenv("SPARK_MASTER", "local[*]"),
        checkpoint_path=os.getenv(
            "CHECKPOINT_PATH", "./data/spark-checkpoints/clickstream"
        ),
        window_duration=os.getenv("WINDOW_DURATION", "5 seconds"),
        watermark_delay=os.getenv("WATERMARK_DELAY", "30 seconds"),
        bin_size=int(os.getenv("BIN_SIZE", "10")),
        redis_host=os.getenv("REDIS_HOST", "localhost"),
        redis_port=int(os.getenv("REDIS_PORT", "16379")),
        redis_ttl_sec=int(os.getenv("REDIS_TTL_SEC", "120")),
        influx_url=os.getenv("INFLUX_URL", "http://localhost:8087"),
        influx_token=os.getenv("INFLUX_TOKEN", "clickstream-dev-token"),
        influx_org=os.getenv("INFLUX_ORG", "clickstream"),
        influx_bucket=os.getenv("INFLUX_BUCKET", "heatmap"),
        minio_endpoint=os.getenv("MINIO_ENDPOINT", "localhost:19000"),
        minio_access_key=os.getenv("MINIO_ACCESS_KEY", "minioadmin"),
        minio_secret_key=os.getenv("MINIO_SECRET_KEY", "minioadmin"),
        minio_bucket=os.getenv("MINIO_BUCKET", "clickstream"),
        minio_secure=os.getenv("MINIO_SECURE", "false").lower() in {"1", "true", "yes"},
        spark_packages=os.getenv(
            "SPARK_PACKAGES",
            "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.5",
        ),
    )
