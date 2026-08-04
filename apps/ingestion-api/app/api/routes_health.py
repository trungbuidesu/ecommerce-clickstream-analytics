"""Health check — readiness tối thiểu cho load balancer / smoke."""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Trả status ok nếu process còn sống."""
    return {"status": "ok"}
