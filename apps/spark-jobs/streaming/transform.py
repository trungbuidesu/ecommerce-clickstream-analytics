"""Parse / filter / window+bin cho mouse tracking heatmap."""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DoubleType,
    LongType,
    StringType,
    StructField,
    StructType,
)

from streaming.constants import SENSITIVE_ZONES

EVENT_SCHEMA = StructType(
    [
        StructField("schema_version", StringType(), True),
        StructField("batch_id", StringType(), True),
        StructField("client_timestamp", LongType(), True),
        StructField("ingest_timestamp", StringType(), True),
        StructField("session_id", StringType(), True),
        StructField("anonymous_user_id", StringType(), True),
        StructField("page_url", StringType(), True),
        StructField("page_type", StringType(), True),
        StructField("referrer", StringType(), True),
        StructField("event_id", StringType(), True),
        StructField("event_type", StringType(), True),
        StructField("timestamp", LongType(), True),
        StructField("x_percent", DoubleType(), True),
        StructField("y_percent", DoubleType(), True),
        StructField("track_id", StringType(), True),
        StructField("track_type", StringType(), True),
        StructField("track_zone", StringType(), True),
    ]
)


def parse_kafka_json(raw_df: DataFrame) -> DataFrame:
    """Parse Kafka value (JSON UTF-8) thành cột event phẳng."""
    parsed = raw_df.select(
        F.col("key").cast("string").alias("kafka_key"),
        F.from_json(F.col("value").cast("string"), EVENT_SCHEMA).alias("e"),
        F.col("topic"),
        F.col("partition"),
        F.col("offset"),
    ).select("kafka_key", "topic", "partition", "offset", "e.*")
    return parsed


def filter_and_mask(events_df: DataFrame) -> DataFrame:
    """Lọc event rác và vùng nhạy cảm; giữ schema_version + event_id hợp lệ.

    - Bắt buộc schema_version / event_id / session_id / event_type.
    - Drop track_zone nhạy cảm hoặc page_type checkout khi có tọa độ form.
    - Tọa độ ngoài [0, 100] bị loại (nếu có tọa độ).
    """
    zone = F.lower(F.coalesce(F.col("track_zone"), F.lit("")))
    sensitive = zone.isin(list(SENSITIVE_ZONES))

    has_xy = F.col("x_percent").isNotNull() & F.col("y_percent").isNotNull()
    xy_ok = (~has_xy) | (
        (F.col("x_percent") >= 0)
        & (F.col("x_percent") <= 100)
        & (F.col("y_percent") >= 0)
        & (F.col("y_percent") <= 100)
    )

    return events_df.filter(
        F.col("schema_version").isNotNull()
        & (F.col("schema_version") != "")
        & F.col("event_id").isNotNull()
        & (F.col("event_id") != "")
        & F.col("session_id").isNotNull()
        & (F.col("session_id") != "")
        & F.col("event_type").isNotNull()
        & ~sensitive
        & xy_ok
    )


def with_event_time_and_bins(events_df: DataFrame, bin_size: int) -> DataFrame:
    """Gắn event_time từ timestamp ms và bin_x/bin_y (lưới viewport %)."""
    size = float(bin_size)
    return (
        events_df.withColumn(
            "event_time",
            (F.col("timestamp") / F.lit(1000.0)).cast("timestamp"),
        )
        .withColumn(
            "bin_x",
            F.when(
                F.col("x_percent").isNotNull(),
                F.floor(F.col("x_percent") / F.lit(size)).cast("int"),
            ),
        )
        .withColumn(
            "bin_y",
            F.when(
                F.col("y_percent").isNotNull(),
                F.floor(F.col("y_percent") / F.lit(size)).cast("int"),
            ),
        )
    )


def heatmap_events(events_df: DataFrame) -> DataFrame:
    """Chỉ event có tọa độ dùng cho heatmap (mouse_move / click / …)."""
    return events_df.filter(
        F.col("bin_x").isNotNull()
        & F.col("bin_y").isNotNull()
        & F.col("event_type").isin(
            "mouse_move",
            "click",
            "product_card_hover",
            "image_hover",
            "scroll_depth",
        )
    )


def aggregate_heatmap_windows(
    heat_df: DataFrame,
    window_duration: str,
    watermark_delay: str,
) -> DataFrame:
    """Tumbling window: count theo page_type + bin; approx active sessions."""
    return (
        heat_df.withWatermark("event_time", watermark_delay)
        .groupBy(
            F.window("event_time", window_duration).alias("w"),
            F.col("page_type"),
            F.col("bin_x"),
            F.col("bin_y"),
        )
        .agg(
            F.count(F.lit(1)).alias("count"),
            F.approx_count_distinct("session_id").alias("active_sessions"),
        )
        .select(
            F.col("w.start").alias("window_start"),
            F.col("w.end").alias("window_end"),
            "page_type",
            "bin_x",
            "bin_y",
            "count",
            "active_sessions",
        )
    )
