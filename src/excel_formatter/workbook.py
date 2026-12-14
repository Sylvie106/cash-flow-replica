from typing import Any, Dict, List

from domain.models import EngineResult, PeriodBreakdown, StagePeriodBreakdown


class WorkbookSchema:
    def __init__(self, cash_flow_rows: List[Dict[str, Any]], stage_rows: List[Dict[str, Any]]):
        self.cash_flow_rows = cash_flow_rows
        self.stage_rows = stage_rows


def _format_cash_flow_row(period: PeriodBreakdown) -> Dict[str, Any]:
    row = {
        "Period": period.period,
        "Total Cash Outflows": sum(period.outflows.values()),
        "Total Cash Inflows": sum(period.inflows.values()),
        "Net Cash Flow (Period)": period.net_after_financing,
        "Cumulative Cash Flow": 0.0,
    }
    for category, value in period.outflows.items():
        row[f"Out: {category}"] = -value
    for category, value in period.inflows.items():
        row[f"In: {category}"] = value
    row["Draws"] = sum(period.financing_draws.values())
    row["Repayments"] = sum(period.financing_repayments.values())
    for name, bal in period.balances.items():
        row[f"{name} Balance"] = bal
    row["Interest Paid"] = sum(period.interest_paid.values())
    return row


def _format_stage_row(stage_period: StagePeriodBreakdown) -> Dict[str, Any]:
    row = {
        "Stage": stage_period.stageId,
        "Period": stage_period.period,
        "Stage Net Cash Flow (Pre-Allocation)": sum(stage_period.inflows.values()) - sum(stage_period.outflows.values()),
        "Add: Global Costs Allocated": sum(stage_period.global_allocations.values()),
    }
    row["Stage Net Cash Flow (Post-Allocation)"] = row["Stage Net Cash Flow (Pre-Allocation)"] + row["Add: Global Costs Allocated"]
    return row


def build_workbook_schema(result: EngineResult) -> WorkbookSchema:
    cash_rows: List[Dict[str, Any]] = []
    stage_rows: List[Dict[str, Any]] = []
    cumulative = 0.0
    for period in result.cash_flow_timeline:
        row = _format_cash_flow_row(period)
        cumulative += row["Net Cash Flow (Period)"]
        row["Cumulative Cash Flow"] = cumulative
        cash_rows.append(row)
    for stage_id, periods in result.stage_cash_flows.items():
        for p in periods:
            stage_rows.append(_format_stage_row(p))
    return WorkbookSchema(cash_flow_rows=cash_rows, stage_rows=stage_rows)
