from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Union


class TimeUnit(str, Enum):
    MONTHLY = "Monthly"
    QUARTERLY = "Quarterly"
    HALF_YEARLY = "Half-Yearly"
    YEARLY = "Yearly"


class DistributionType(str, Enum):
    EVEN = "even"
    S_CURVE = "s_curve"
    CUSTOM = "custom"


class FundingType(str, Enum):
    EQUITY = "equity"
    DEBT = "debt"


class InterestMethod(str, Enum):
    SIMPLE = "simple"
    COMPOUND = "compound"
    CAPITALIZED = "capitalized"


class GlobalCostAllocationMethod(str, Enum):
    PRO_RATA = "proRata"
    UPFRONT = "upfront"
    SPREAD = "spread"


@dataclass
class ActivePeriods:
    start: int
    end: int


@dataclass
class Stage:
    stageId: str
    stageName: str
    activePeriods: ActivePeriods


@dataclass
class TaxTreatment:
    isInclusive: bool
    rate: float  # expressed as decimal e.g. 0.05 for 5%


@dataclass
class CashFlowItem:
    id: str
    description: str
    category: str
    amount: float
    startPeriod: Union[int, str]
    duration: int
    distribution: Union[str, List[float]]
    stageAllocation: Union[float, Dict[str, float]]
    isGlobalCost: bool
    taxTreatment: Optional[TaxTreatment] = None


@dataclass
class FundingSource:
    name: str
    type: FundingType
    limit: Optional[float]
    interestRate: float  # annual rate as decimal
    repaymentPriority: int
    interestMethod: InterestMethod


@dataclass
class InputPayload:
    timeUnit: TimeUnit
    totalPeriods: int
    projectStartDate: str
    stages: List[Stage]
    cashFlowItems: List[CashFlowItem]
    fundingSources: List[FundingSource]
    globalCostAllocationMethod: GlobalCostAllocationMethod


@dataclass
class PeriodBreakdown:
    period: int
    inflows: Dict[str, float] = field(default_factory=dict)
    outflows: Dict[str, float] = field(default_factory=dict)
    net_before_financing: float = 0.0
    net_after_financing: float = 0.0
    financing_draws: Dict[str, float] = field(default_factory=dict)
    financing_repayments: Dict[str, float] = field(default_factory=dict)
    interest_paid: Dict[str, float] = field(default_factory=dict)
    balances: Dict[str, float] = field(default_factory=dict)


@dataclass
class StagePeriodBreakdown:
    stageId: str
    period: int
    inflows: Dict[str, float] = field(default_factory=dict)
    outflows: Dict[str, float] = field(default_factory=dict)
    global_allocations: Dict[str, float] = field(default_factory=dict)


@dataclass
class EngineResult:
    cash_flow_timeline: List[PeriodBreakdown]
    stage_cash_flows: Dict[str, List[StagePeriodBreakdown]]
    project_irr: Optional[float]
    project_npv: Optional[float]
    stage_irr: Dict[str, Optional[float]]
    stage_npv: Dict[str, Optional[float]]
