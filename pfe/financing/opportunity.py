"""Opportunity cost of capital calculator."""

from decimal import Decimal
from typing import List, Optional

from pfe.core.models import Position, PrimeBroker, MarginRequirement


class OpportunityCostCalculator:
    """Calculates opportunity cost of capital tied up in margin."""

    def calculate(
        self,
        margin_requirement: MarginRequirement,
        risk_free_rate: Optional[float] = None,
        period_days: int = 1,
    ) -> Decimal:
        """
        Calculate opportunity cost of capital.

        Opportunity cost = Margin * RiskFreeRate * (period_days / 365)

        Args:
            margin_requirement: Margin requirement
            risk_free_rate: Risk-free rate (defaults to 0.02 = 2%)
            period_days: Number of days for cost calculation

        Returns:
            Opportunity cost
        """
        if risk_free_rate is None:
            risk_free_rate = 0.02  # Default 2% annual

        margin = margin_requirement.margin_amount
        rate = Decimal(str(risk_free_rate))
        cost = margin * rate * Decimal(str(period_days)) / Decimal("365")

        return cost

    def calculate_haircut_funding_cost(
        self,
        positions: List[Position],
        pb: PrimeBroker,
        funding_rate: Optional[float] = None,
        period_days: int = 1,
    ) -> Decimal:
        """
        Calculate funding cost for haircut portion of positions.

        This represents the cost of funding the haircut amount that cannot be
        financed via repo.

        Args:
            positions: List of positions
            pb: Prime broker
            funding_rate: Funding rate (defaults to repo rate + spread)
            period_days: Number of days for cost calculation

        Returns:
            Haircut funding cost
        """
        if funding_rate is None:
            # Default to repo rate + 50bps spread
            avg_repo = sum(
                pb.get_repo_rate(pos.currency) for pos in positions if positions
            ) / max(len(positions), 1)
            funding_rate = avg_repo + 0.005

        total_cost = Decimal("0.0")

        for position in positions:
            notional = position.notional
            asset_type = position.asset.asset_type
            haircut = Decimal(str(pb.get_haircut(asset_type)))
            haircut_amount = notional * haircut

            rate = Decimal(str(funding_rate))
            cost = haircut_amount * rate * Decimal(str(period_days)) / Decimal("365")
            total_cost += cost

        return total_cost


def calculate_opportunity_cost(
    margin_requirement: MarginRequirement,
    risk_free_rate: Optional[float] = None,
    period_days: int = 1,
) -> Decimal:
    """Convenience function for opportunity cost calculation."""
    calculator = OpportunityCostCalculator()
    return calculator.calculate(margin_requirement, risk_free_rate, period_days)

