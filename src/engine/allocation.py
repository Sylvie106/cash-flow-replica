from typing import Dict, List

from domain.models import InputPayload, PeriodBreakdown, StagePeriodBreakdown, Stage, GlobalCostAllocationMethod
from engine.timeline import _build_weights


def _init_stage_timelines(stages: List[Stage], total_periods: int) -> Dict[str, List[StagePeriodBreakdown]]:
    return {stage.stageId: [StagePeriodBreakdown(stageId=stage.stageId, period=i) for i in range(total_periods + 1)] for stage in stages}


def _stage_allocation_map(stage_allocation, stages: List[Stage]) -> Dict[str, float]:
    if isinstance(stage_allocation, dict):
        total = sum(stage_allocation.values()) or 1.0
        return {k: v / total for k, v in stage_allocation.items() if any(s.stageId == k for s in stages)}
    if len(stages) == 1:
        return {stages[0].stageId: 1.0}
    share = 1.0 / len(stages)
    return {stage.stageId: share for stage in stages}


def _active_stage_ids(stages: List[Stage], period_idx: int) -> List[str]:
    return [stage.stageId for stage in stages if stage.activePeriods.start <= period_idx <= stage.activePeriods.end]


def _allocate_items_to_stages(payload: InputPayload, stage_timelines: Dict[str, List[StagePeriodBreakdown]], global_costs: List[float]) -> None:
    for item in payload.cashFlowItems:
        start = item.startPeriod if isinstance(item.startPeriod, int) else 0
        weights = _build_weights(item.distribution, item.duration)
        alloc_map = _stage_allocation_map(item.stageAllocation, payload.stages)
        for idx in range(item.duration):
            period_idx = start + idx
            if period_idx >= len(global_costs):
                break
            amount = item.amount * weights[idx]
            if item.taxTreatment and item.taxTreatment.isInclusive:
                amount = amount / (1.0 + item.taxTreatment.rate)
            if item.isGlobalCost:
                global_costs[period_idx] -= amount
                continue
            for stage_id, share in alloc_map.items():
                stage_amount = amount * share
                target = stage_timelines[stage_id][period_idx]
                if stage_amount >= 0:
                    bucket = target.outflows
                    value = stage_amount
                else:
                    bucket = target.inflows
                    value = -stage_amount
                bucket[item.category] = bucket.get(item.category, 0.0) + value


def _apply_global_allocation(payload: InputPayload, stage_timelines: Dict[str, List[StagePeriodBreakdown]], global_costs: List[float]) -> None:
    if not payload.stages:
        return
    if payload.globalCostAllocationMethod == GlobalCostAllocationMethod.PRO_RATA:
        for idx, total_cost in enumerate(global_costs):
            if total_cost == 0:
                continue
            active_ids = _active_stage_ids(payload.stages, idx) or [s.stageId for s in payload.stages]
            base_total = 0.0
            per_stage_base: Dict[str, float] = {}
            for stage_id in active_ids:
                base = sum(stage_timelines[stage_id][idx].outflows.values())
                per_stage_base[stage_id] = base
                base_total += base
            for stage_id in active_ids:
                weight = (per_stage_base[stage_id] / base_total) if base_total > 0 else (1.0 / len(active_ids))
                share = total_cost * weight
                alloc = stage_timelines[stage_id][idx].global_allocations
                alloc["global_cost"] = alloc.get("global_cost", 0.0) + share
    elif payload.globalCostAllocationMethod == GlobalCostAllocationMethod.UPFRONT:
        total_cost = sum(global_costs)
        base_per_stage: Dict[str, float] = {
            stage.stageId: sum(sum(p.outflows.values()) for p in stage_timelines[stage.stageId]) for stage in payload.stages
        }
        base_total = sum(base_per_stage.values())
        for stage in payload.stages:
            weight = (base_per_stage[stage.stageId] / base_total) if base_total > 0 else (1.0 / len(payload.stages))
            share = total_cost * weight
            alloc = stage_timelines[stage.stageId][stage.activePeriods.start].global_allocations
            alloc["global_cost"] = alloc.get("global_cost", 0.0) + share
    elif payload.globalCostAllocationMethod == GlobalCostAllocationMethod.SPREAD:
        total_cost = sum(global_costs)
        if not payload.stages:
            return
        per_stage_total = total_cost / len(payload.stages)
        for stage in payload.stages:
            active_periods = stage.activePeriods.end - stage.activePeriods.start + 1
            if active_periods <= 0:
                continue
            per_period_share = per_stage_total / active_periods
            for idx in range(stage.activePeriods.start, stage.activePeriods.end + 1):
                alloc = stage_timelines[stage.stageId][idx].global_allocations
                alloc["global_cost"] = alloc.get("global_cost", 0.0) + per_period_share


def allocate_stages(payload: InputPayload, timeline: List[PeriodBreakdown]) -> Dict[str, List[StagePeriodBreakdown]]:
    stage_timelines = _init_stage_timelines(payload.stages, payload.totalPeriods)
    global_costs = [0.0 for _ in range(payload.totalPeriods + 1)]
    _allocate_items_to_stages(payload, stage_timelines, global_costs)
    for idx, period in enumerate(timeline):
        financing_net = sum(period.financing_draws.values()) - sum(period.financing_repayments.values())
        global_costs[idx] += financing_net
        global_costs[idx] -= sum(period.interest_paid.values())
    _apply_global_allocation(payload, stage_timelines, global_costs)
    return stage_timelines
