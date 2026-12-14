"""Per-period metrics for evenly spaced series."""
from math import isfinite
from typing import Iterable, Optional


def npv(rate: float, cashflows: Iterable[float]) -> float:
    if not isfinite(rate) or rate <= -1:
        raise ValueError("Discount rate must be finite and greater than -1")
    value = 0.0
    for amount in reversed(list(cashflows)):
        value = amount + value / (1 + rate)
    return value


def irr(cashflows: Iterable[float], guess: float = 0.1, iterations: int = 100) -> Optional[float]:
    """Return a converged Newton root, or None for unsupported or failed cases."""
    values = list(cashflows)
    if not any(v < 0 for v in values) or not any(v > 0 for v in values):
        return None
    scale = max(map(abs, values))
    rate = guess
    for _ in range(iterations):
        if not isfinite(rate) or rate <= -1:
            return None
        factor = 1 / (1 + rate)
        value = slope = 0.0
        for amount in reversed(values):
            slope = slope * factor - value * factor * factor
            value = amount / scale + value * factor
        if not isfinite(value) or not isfinite(slope) or slope == 0:
            return None
        step = value / slope
        if abs(step) < 1e-9 and abs(value) < 1e-9:
            return rate
        rate -= step
    return None
