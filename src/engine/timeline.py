import math
from typing import List, Dict

from domain.models import CashFlowItem, PeriodBreakdown, InputPayload, DistributionType


def _s_curve_weights(duration: int) -> List[float]:
    if duration <= 0:
        return []
    def ease(x: float) -> float:
        return 0.5 * (1 - math.cos(math.pi * x))
    weights: List[float] = []
    prev = 0.0
    for i in range(1, duration + 1):
        current = ease(i / duration)
        weights.append(current - prev)
        prev = current
    total = sum(weights) or 1.0
    return [w / total for w in weights]


def _build_weights(distribution, duration: int) -> List[float]:
    if type(duration) is not int or duration < 1:
        raise ValueError("duration must be a positive integer")
    if isinstance(distribution, list):
        if len(distribution) != duration or not all(
            math.isfinite(w) and w >= 0 for w in distribution
        ) or sum(distribution) <= 0:
            raise ValueError("Expected one nonnegative weight per period and a positive sum")
        total = sum(distribution) or 1.0
        return [x / total for x in distribution]
    if distribution == DistributionType.EVEN.value or distribution == DistributionType.EVEN:
        return [1.0 / duration for _ in range(duration)]
    if distribution == DistributionType.S_CURVE:
        return _s_curve_weights(duration)
    raise ValueError("Expected even, s_curve or a list of weights")


def expand_cash_flow_items(payload: InputPayload) -> List[PeriodBreakdown]:
    if type(payload.totalPeriods) is not int or payload.totalPeriods < 0:
        raise ValueError("totalPeriods must be a nonnegative integer")
    stage_ids = {s.stageId for s in payload.stages}
    if not stage_ids or len(stage_ids) != len(payload.stages):
        raise ValueError("Provide at least one stage and unique stage IDs")
    for stage in payload.stages:
        bounds = stage.activePeriods
        if not 0 <= bounds.start <= bounds.end <= payload.totalPeriods:
            raise ValueError("Stage lies outside the project timeline")
    periods: List[PeriodBreakdown] = [PeriodBreakdown(period=i) for i in range(payload.totalPeriods + 1)]
    for item in payload.cashFlowItems:
        start = item.startPeriod
        if type(start) is not int or start < 0 or not math.isfinite(item.amount):
            raise ValueError("Expected a valid start period and finite amount")
        shares = item.stageAllocation
        if isinstance(shares, dict) and (
            not set(shares) <= stage_ids or not all(math.isfinite(v) and v >= 0 for v in shares.values())
            or sum(shares.values()) <= 0
        ):
            raise ValueError("Invalid stage weights or unknown stage")
        if not isinstance(shares, dict) and shares != 1:
            raise ValueError("Use an explicit mapping for non-uniform stage weights")
        weights = _build_weights(item.distribution, item.duration)
        if start + item.duration > len(periods):
            raise ValueError("Cash flow extends beyond the project timeline")
        for idx in range(item.duration):
            period_idx = start + idx
            if period_idx >= len(periods):
                break
            amount = item.amount * weights[idx]
            if item.taxTreatment and item.taxTreatment.isInclusive:
                tax_base = 1.0 + item.taxTreatment.rate
                amount = amount / tax_base
            if amount >= 0:
                bucket = periods[period_idx].outflows
                value = amount
            else:
                bucket = periods[period_idx].inflows
                value = -amount
            bucket[item.category] = bucket.get(item.category, 0.0) + value
    for p in periods:
        total_in = sum(p.inflows.values())
        total_out = sum(p.outflows.values())
        p.net_before_financing = total_in - total_out
    return periods
