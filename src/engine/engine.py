from typing import Optional, List

from domain.models import EngineResult, InputPayload
from engine.timeline import expand_cash_flow_items
from engine.funding import run_funding_engine
from engine.allocation import allocate_stages
from engine.metrics import irr, npv


def run_engine(payload: InputPayload, discount_rate: Optional[float] = None) -> EngineResult:
    timeline = expand_cash_flow_items(payload)
    run_funding_engine(payload, timeline)
    stage_timelines = allocate_stages(payload, timeline)
    project_cashflows: List[float] = [p.net_after_financing for p in timeline]
    project_irr = irr(project_cashflows)
    project_npv = npv(discount_rate, project_cashflows) if discount_rate is not None else None
    stage_irr = {}
    stage_npv = {}
    for stage_id, periods in stage_timelines.items():
        series = [p.global_allocations.get("global_cost", 0.0) + sum(p.inflows.values()) - sum(p.outflows.values()) for p in periods]
        stage_irr[stage_id] = irr(series)
        stage_npv[stage_id] = npv(discount_rate, series) if discount_rate is not None else None
    return EngineResult(
        cash_flow_timeline=timeline,
        stage_cash_flows=stage_timelines,
        project_irr=project_irr,
        project_npv=project_npv,
        stage_irr=stage_irr,
        stage_npv=stage_npv,
    )
