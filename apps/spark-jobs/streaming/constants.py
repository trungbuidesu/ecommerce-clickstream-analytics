"""Hằng số filter/mask (không phụ thuộc PySpark)."""

# Heuristic: zones liên quan form checkout (không log nội dung form)
SENSITIVE_ZONES = frozenset(
    {
        "checkout",
        "checkout_form",
        "payment",
        "form",
        "pii",
    }
)
