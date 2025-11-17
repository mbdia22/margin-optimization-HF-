"""Repo financing cost calculator."""

from decimal import Decimal
from typing import List

from pfe.core.models import Position, PrimeBroker, FinancingCost, PositionSide


class RepoFinancingCalculator:
    """Calculates repo financing costs for long positions."""

    def calculate(
        self,
        positions: List[Position],
        pb: PrimeBroker,
        period_days: int = 1,
    ) -> Decimal:
        """
        Calculate repo financing cost for long positions.

        Cost = Notional * RepoRate * (period_days / 365)

        Args:
            positions: List of positions
            pb: Prime broker with repo rates
            period_days: Number of days for cost calculation

        Returns:
            Total repo financing cost
        """
        total_cost = Decimal("0.0")

        for position in positions:
            if position.side == PositionSide.LONG:
                notional = position.notional
                repo_rate = Decimal(str(pb.get_repo_rate(position.currency)))
                cost = notional * repo_rate * Decimal(str(period_days)) / Decimal("365")
                total_cost += cost

        return total_cost


def calculate_repo_cost(
    positions: List[Position],
    pb: PrimeBroker,
    period_days: int = 1,
) -> Decimal:
    """Convenience function for repo cost calculation."""
    calculator = RepoFinancingCalculator()
    return calculator.calculate(positions, pb, period_days)

