"""How numbers are written, in the reports and in the app."""

import math


def rupees(value: float | None) -> str:
    """Write an amount the Indian way: 217500 becomes ₹2,17,500."""
    if value is None or math.isnan(value):
        return ""
    digits = f"{abs(value):.0f}"
    head, tail = digits[:-3], digits[-3:]
    while len(head) > 2:
        head, tail = head[:-2], f"{head[-2:]},{tail}"
    return ("-" if value <= -0.5 else "") + "₹" + (f"{head},{tail}" if head else tail)
