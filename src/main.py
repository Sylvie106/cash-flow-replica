import sys
import json
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from domain.models import (
    InputPayload,
    TimeUnit,
    Stage,
    ActivePeriods,
    CashFlowItem,
    TaxTreatment,
    FundingSource,
    FundingType,
    InterestMethod,
    GlobalCostAllocationMethod,
)
from engine.engine import run_engine


def demo_payload() -> InputPayload:
    return load_payload_from_json(ROOT.parent / "examples" / "workshop.json")


def load_payload_from_json(path: str | Path) -> InputPayload:
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    def _time_unit(val: str) -> TimeUnit:
        return TimeUnit(val)

    def _interest_method(val: str | None) -> InterestMethod:
        return InterestMethod(val) if val else InterestMethod.SIMPLE

    def _funding_type(val: str) -> FundingType:
        return FundingType(val)

    stages = [
        Stage(
            stageId=st['stageId'],
            stageName=st.get('stageName', st['stageId']),
            activePeriods=ActivePeriods(start=st['activePeriods']['start'], end=st['activePeriods']['end']),
        )
        for st in data.get('stages', [])
    ]

    items = []
    for it in data.get('cashFlowItems', []):
        tax = None
        if it.get('taxTreatment'):
            tax = TaxTreatment(
                isInclusive=it['taxTreatment'].get('isInclusive', False),
                rate=it['taxTreatment'].get('rate', 0.0),
            )
        items.append(
            CashFlowItem(
                id=it['id'],
                description=it.get('description', it['id']),
                category=it['category'],
                amount=it['amount'],
                startPeriod=it.get('startPeriod', 0),
                duration=it.get('duration', 1),
                distribution=it.get('distribution', 'even'),
                stageAllocation=it.get('stageAllocation', 1.0),
                isGlobalCost=it.get('isGlobalCost', False),
                taxTreatment=tax,
            )
        )

    funding = [
        FundingSource(
            name=fs['name'],
            type=_funding_type(fs['type']),
            limit=fs.get('limit'),
            interestRate=fs.get('interestRate', 0.0),
            repaymentPriority=fs.get('repaymentPriority', 1),
            interestMethod=_interest_method(fs.get('interestMethod')),
        )
        for fs in data.get('fundingSources', [])
    ]

    return InputPayload(
        timeUnit=_time_unit(data['timeUnit']),
        totalPeriods=data['totalPeriods'],
        projectStartDate=data['projectStartDate'],
        stages=stages,
        cashFlowItems=items,
        fundingSources=funding,
        globalCostAllocationMethod=GlobalCostAllocationMethod(data.get('globalCostAllocationMethod', 'proRata')),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Cash flow engine")
    parser.add_argument("--config", help="Path to JSON config for InputPayload")
    parser.add_argument("--output", default="out/workshop.xlsx", help="Output Excel path")
    args = parser.parse_args()

    payload = load_payload_from_json(args.config) if args.config else demo_payload()
    result = run_engine(payload)
    from excel_formatter.writer import write_excel
    output = write_excel(result, payload, output_path=args.output)
    rate = result.project_irr
    print("IRR per period:", "n/a" if rate is None else f"{rate:.4%}")
    print(f"Periods generated: {len(result.cash_flow_timeline)}")
    print(f"Excel written: {output}")


if __name__ == "__main__":
    main()
