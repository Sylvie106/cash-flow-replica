from dataclasses import dataclass
from typing import Dict, List

from domain.models import InputPayload, PeriodBreakdown, FundingSource, InterestMethod, FundingType


@dataclass
class FundingSourceState:
    source: FundingSource
    balance: float = 0.0


@dataclass
class FundingEngineState:
    sources: Dict[str, FundingSourceState]


def _period_rate(source: FundingSource, periods_per_year: float) -> float:
    return source.interestRate / periods_per_year


def _calc_periods_per_year(time_unit: str) -> float:
    if time_unit == "Monthly":
        return 12.0
    if time_unit == "Quarterly":
        return 4.0
    if time_unit == "Half-Yearly":
        return 2.0
    return 1.0


def run_funding_engine(payload: InputPayload, timeline: List[PeriodBreakdown]) -> None:
    periods_per_year = _calc_periods_per_year(payload.timeUnit.value)
    states: Dict[str, FundingSourceState] = {
        src.name: FundingSourceState(source=src) for src in payload.fundingSources
    }
    for period in timeline:
        opening_balances = {name: state.balance for name, state in states.items()}
        net = period.net_before_financing

        deficit = max(-net, 0.0)
        total_draw = 0.0
        for src in payload.fundingSources:
            if deficit <= 0:
                break
            state = states[src.name]
            available = float("inf") if src.limit is None else max(src.limit - state.balance, 0.0)
            draw = min(deficit, available)
            if draw > 0:
                state.balance += draw
                period.financing_draws[src.name] = draw
                deficit -= draw
                total_draw += draw
        net += total_draw

        surplus = max(net, 0.0)
        total_repay = 0.0
        repay_order = sorted(payload.fundingSources, key=lambda x: x.repaymentPriority)
        for src in repay_order:
            if surplus <= 0:
                break
            state = states[src.name]
            repay = min(surplus, state.balance)
            if repay > 0:
                state.balance -= repay
                period.financing_repayments[src.name] = repay
                surplus -= repay
                total_repay += repay
        net -= total_repay

        for src_name, state in states.items():
            src = state.source
            rate = _period_rate(src, periods_per_year)
            interest = opening_balances[src_name] * rate
            if src.type == FundingType.EQUITY:
                interest = 0.0
            if interest <= 0:
                continue
            if src.interestMethod == InterestMethod.SIMPLE:
                period.interest_paid[src_name] = interest
                net -= interest
            else:
                state.balance += interest

        for src_name, state in states.items():
            period.balances[src_name] = state.balance

        period.net_after_financing = net
