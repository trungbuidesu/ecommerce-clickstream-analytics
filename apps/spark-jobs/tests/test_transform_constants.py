"""Unit-oriented checks for filter heuristics (no full Spark cluster)."""

from streaming.constants import SENSITIVE_ZONES


def test_sensitive_zones_include_checkout() -> None:
    assert "checkout" in SENSITIVE_ZONES
    assert "checkout_form" in SENSITIVE_ZONES
