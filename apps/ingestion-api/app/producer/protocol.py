"""Protocol producer — cho phép inject mock trong pytest."""

from __future__ import annotations

from typing import Any, Protocol


class EventProducer(Protocol):
    """Hợp đồng produce event sang topic raw / invalid."""

    async def start(self) -> None:
        """Mở kết nối tới broker."""
        ...

    async def stop(self) -> None:
        """Đóng producer an toàn."""
        ...

    async def produce_raw(self, key: str, value: dict[str, Any]) -> None:
        """Gửi bản ghi hợp lệ vào topic raw-events."""
        ...

    async def produce_invalid(self, key: str, value: dict[str, Any]) -> None:
        """Gửi bản ghi lỗi vào topic invalid-events."""
        ...
