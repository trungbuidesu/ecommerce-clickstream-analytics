"""Cấu hình runtime từ biến môi trường (pydantic-settings)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Thiết lập Ingestion API: broker, topic, CORS, log level."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ingestion-api"
    log_level: str = "INFO"

    redpanda_bootstrap_servers: str = "localhost:19092"
    topic_raw_events: str = "clickstream.raw-events"
    topic_invalid_events: str = "clickstream.invalid-events"

    cors_origins: str = "http://localhost:5173"

    max_events_per_batch: int = 100
    max_body_bytes: int = 1_048_576

    kafka_enabled: bool = True

    def cors_origin_list(self) -> list[str]:
        """Tách danh sách origin CORS từ chuỗi CSV."""
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Trả Settings singleton (cache) để inject vào app."""
    return Settings()
