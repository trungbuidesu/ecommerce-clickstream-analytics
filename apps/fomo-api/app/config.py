"""Cấu hình runtime từ biến môi trường (pydantic-settings)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Thiết lập FOMO API: Redis, CORS, log level."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "fomo-api"
    log_level: str = "INFO"

    redis_host: str = "localhost"
    redis_port: int = 16379
    redis_socket_timeout: float = 2.0

    cors_origins: str = "http://localhost:5173"

    def cors_origin_list(self) -> list[str]:
        """Tách danh sách origin CORS từ chuỗi CSV."""
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Trả Settings singleton (cache) để inject vào app."""
    return Settings()
