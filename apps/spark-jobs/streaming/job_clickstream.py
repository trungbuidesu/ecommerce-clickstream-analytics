"""Entry PySpark Structured Streaming – mouse tracking / clickstream.

Consume Redpanda → filter/mask → window+bin → Redis / Influx / MinIO.
"""

from __future__ import annotations

import os

from pyspark.sql import SparkSession

from streaming.config import load_settings
from streaming.logging_setup import configure_logging, get_logger
from streaming.sinks import make_agg_foreach_batch, make_cold_foreach_batch
from streaming.transform import (
    aggregate_heatmap_windows,
    filter_and_mask,
    heatmap_events,
    parse_kafka_json,
    with_event_time_and_bins,
)


def build_spark(master: str, packages: str) -> SparkSession:
    """Tạo SparkSession local; Kafka jars đã có trong image (không cần Ivy)."""
    driver_memory = os.getenv("SPARK_DRIVER_MEMORY", "2g")
    builder = (
        SparkSession.builder.appName("clickstream-mouse-tracking")
        .master(master)
        .config("spark.driver.memory", driver_memory)
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.enabled", "false")
    )
    # packages optional if jars pre-bundled in Docker image
    if packages and os.getenv("SPARK_DOWNLOAD_PACKAGES", "false").lower() in {
        "1",
        "true",
        "yes",
    }:
        builder = builder.config("spark.jars.packages", packages)
    return builder.getOrCreate()


def main() -> int:
    """Chạy dual sink: cold Parquet + hot heatmap aggregation."""
    configure_logging("INFO")
    log = get_logger("spark-jobs.job")
    settings = load_settings()

    os.makedirs(settings.checkpoint_path, exist_ok=True)
    cold_checkpoint = os.path.join(settings.checkpoint_path, "cold")
    agg_checkpoint = os.path.join(settings.checkpoint_path, "agg")
    os.makedirs(cold_checkpoint, exist_ok=True)
    os.makedirs(agg_checkpoint, exist_ok=True)

    log.info(
        "job_start bootstrap=%s topic=%s checkpoint=%s",
        settings.bootstrap_servers,
        settings.kafka_topic,
        settings.checkpoint_path,
    )

    spark = build_spark(settings.spark_master, settings.spark_packages)
    spark.sparkContext.setLogLevel("WARN")

    raw = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", settings.bootstrap_servers)
        .option("subscribe", settings.kafka_topic)
        .option("startingOffsets", settings.kafka_starting_offsets)
        .option("failOnDataLoss", "false")
        .load()
    )

    parsed = parse_kafka_json(raw)
    filtered = filter_and_mask(parsed)
    enriched = with_event_time_and_bins(filtered, settings.bin_size)
    heat = heatmap_events(enriched)
    agg = aggregate_heatmap_windows(
        heat,
        settings.window_duration,
        settings.watermark_delay,
    )

    cold_query = (
        enriched.writeStream.outputMode("append")
        .foreachBatch(make_cold_foreach_batch(settings))
        .option("checkpointLocation", cold_checkpoint)
        .trigger(processingTime="5 seconds")
        .start()
    )

    agg_query = (
        agg.writeStream.outputMode("update")
        .foreachBatch(make_agg_foreach_batch(settings))
        .option("checkpointLocation", agg_checkpoint)
        .trigger(processingTime="5 seconds")
        .start()
    )

    log.info(
        "queries_started cold_id=%s agg_id=%s",
        cold_query.id,
        agg_query.id,
    )

    spark.streams.awaitAnyTermination()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        get_logger("spark-jobs.job").info("job_interrupted")
        raise SystemExit(0) from None
    except Exception:
        get_logger("spark-jobs.job").exception("job_fatal")
        raise SystemExit(1) from None
