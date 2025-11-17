"""Core data models for the PFE system."""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Optional, Set
from enum import Enum


class AssetType(Enum):
    """Asset type enumeration."""

    EQUITY = "equity"
    BOND = "bond"
    FUTURE = "future"
    OPTION = "option"
    FX = "fx"
    COMMODITY = "commodity"


class PositionSide(Enum):
    """Position side enumeration."""

    LONG = "long"
    SHORT = "short"


@dataclass(frozen=True)
class Asset:
    """Represents a financial asset."""

    symbol: str
    asset_type: AssetType
    currency: str
    isin: Optional[str] = None
    cusip: Optional[str] = None

    def __str__(self) -> str:
        return f"{self.symbol} ({self.asset_type.value})"


@dataclass
class Position:
    """Represents a position in an asset."""

    asset: Asset
    quantity: Decimal
    side: PositionSide
    price: Decimal
    currency: str

    @property
    def notional(self) -> Decimal:
        """Calculate position notional value."""
        return abs(self.quantity * self.price)

    @property
    def signed_quantity(self) -> Decimal:
        """Return signed quantity (positive for long, negative for short)."""
        return self.quantity if self.side == PositionSide.LONG else -self.quantity


@dataclass
class Trade:
    """Represents a trade to be allocated."""

    asset: Asset
    quantity: Decimal
    side: PositionSide
    price: Decimal
    currency: str
    trade_id: Optional[str] = None

    def to_position(self) -> Position:
        """Convert trade to position."""
        return Position(
            asset=self.asset,
            quantity=self.quantity,
            side=self.side,
            price=self.price,
            currency=self.currency,
        )


@dataclass
class PrimeBroker:
    """Represents a prime broker with margin and financing rules."""

    name: str
    margin_model: str  # "haircut", "span", "simm"
    haircut_rules: Dict[str, float] = field(default_factory=dict)  # asset_type -> haircut %
    repo_rates: Dict[str, float] = field(default_factory=dict)  # currency -> rate (annual)
    borrow_rates: Dict[str, float] = field(default_factory=dict)  # symbol -> rate (annual)
    collateral_eligibility: Dict[str, float] = field(
        default_factory=dict
    )  # asset_type -> eligibility %
    min_margin: Decimal = Decimal("0.0")
    margin_multiplier: float = 1.0

    def get_haircut(self, asset_type: AssetType) -> float:
        """Get haircut for asset type."""
        return self.haircut_rules.get(asset_type.value, 0.0)

    def get_repo_rate(self, currency: str) -> float:
        """Get repo rate for currency."""
        return self.repo_rates.get(currency, 0.0)

    def get_borrow_rate(self, symbol: str) -> float:
        """Get stock borrow rate for symbol."""
        return self.borrow_rates.get(symbol, 0.0)

    def get_collateral_eligibility(self, asset_type: AssetType) -> float:
        """Get collateral eligibility percentage."""
        return self.collateral_eligibility.get(asset_type.value, 0.0)


@dataclass
class Collateral:
    """Represents collateral inventory."""

    asset: Asset
    quantity: Decimal
    current_price: Decimal
    currency: str

    @property
    def value(self) -> Decimal:
        """Calculate collateral value."""
        return self.quantity * self.current_price


@dataclass
class Portfolio:
    """Represents a portfolio of positions."""

    positions: List[Position] = field(default_factory=list)
    pb_allocations: Dict[str, List[Position]] = field(
        default_factory=dict
    )  # pb_name -> positions

    def add_position(self, position: Position, pb_name: Optional[str] = None) -> None:
        """Add position to portfolio, optionally allocated to a PB."""
        self.positions.append(position)
        if pb_name:
            if pb_name not in self.pb_allocations:
                self.pb_allocations[pb_name] = []
            self.pb_allocations[pb_name].append(position)

    def get_positions_by_pb(self, pb_name: str) -> List[Position]:
        """Get positions allocated to a specific PB."""
        return self.pb_allocations.get(pb_name, [])

    def get_total_notional(self) -> Decimal:
        """Calculate total portfolio notional."""
        return sum(pos.notional for pos in self.positions)


@dataclass
class MarginRequirement:
    """Represents margin requirement for a PB."""

    pb_name: str
    margin_amount: Decimal
    currency: str
    breakdown: Dict[str, Decimal] = field(default_factory=dict)  # component -> amount

    def __add__(self, other: "MarginRequirement") -> "MarginRequirement":
        """Add two margin requirements (same PB and currency)."""
        if self.pb_name != other.pb_name or self.currency != other.currency:
            raise ValueError("Cannot add margin requirements from different PBs/currencies")
        combined_breakdown = {**self.breakdown}
        for key, value in other.breakdown.items():
            combined_breakdown[key] = combined_breakdown.get(key, Decimal("0")) + value
        return MarginRequirement(
            pb_name=self.pb_name,
            margin_amount=self.margin_amount + other.margin_amount,
            currency=self.currency,
            breakdown=combined_breakdown,
        )


@dataclass
class FinancingCost:
    """Represents financing costs for a PB."""

    pb_name: str
    repo_cost: Decimal = Decimal("0.0")
    borrow_cost: Decimal = Decimal("0.0")
    haircut_funding_cost: Decimal = Decimal("0.0")
    opportunity_cost: Decimal = Decimal("0.0")
    currency: str = "USD"
    period_days: int = 1  # Annualized if period_days != 365

    @property
    def total(self) -> Decimal:
        """Calculate total financing cost."""
        return (
            self.repo_cost
            + self.borrow_cost
            + self.haircut_funding_cost
            + self.opportunity_cost
        )


@dataclass
class CollateralCost:
    """Represents collateral cost (ECC - Effective Collateral Cost)."""

    pb_name: str
    collateral_used: Dict[str, Decimal] = field(default_factory=dict)  # asset_type -> amount
    ecc: Decimal = Decimal("0.0")  # Effective Collateral Cost
    currency: str = "USD"


@dataclass
class TotalCost:
    """Represents total cost breakdown for a PB."""

    pb_name: str
    margin: MarginRequirement
    financing: FinancingCost
    collateral: CollateralCost
    currency: str = "USD"

    @property
    def total(self) -> Decimal:
        """Calculate total cost."""
        return self.margin.margin_amount + self.financing.total + self.collateral.ecc

    def to_dict(self) -> Dict[str, Decimal]:
        """Convert to dictionary for reporting."""
        return {
            "margin": self.margin.margin_amount,
            "repo_cost": self.financing.repo_cost,
            "borrow_cost": self.financing.borrow_cost,
            "haircut_funding": self.financing.haircut_funding_cost,
            "opportunity_cost": self.financing.opportunity_cost,
            "collateral_cost": self.collateral.ecc,
            "total": self.total,
        }

