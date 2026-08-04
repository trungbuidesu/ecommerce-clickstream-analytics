"""Cấu hình logging chuẩn cho Spark job (không dump PII)."""

from __future__ import annotations

import logging
import sys


def configure_logging(level: str = "INFO") -> logging.Logger:
    """Khởi tạo logger ứng dụng cho driver / foreachBatch.

    Chỉ log metadata vận hành (batch_id, counts, sink status).
    """
    root = logging.getLogger("spark-jobs")
    if root.handlers:
        return root

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    )
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.propagate = False
    return root


def get_logger(name: str = "spark-jobs") -> logging.Logger:
    """Lấy logger theo tên module."""
    return logging.getLogger(name)
