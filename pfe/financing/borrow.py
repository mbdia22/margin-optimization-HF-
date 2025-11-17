"""Stock borrow financing cost calculator."""

from decimal import Decimal
from typing import List

from pfe.core.models import Position, PrimeBroker, PositionSide


class BorrowFinancingCalculator:
    """Calculates stock borrow fees for short positions."""

    def calculate(
        self,
        positions: List[Position],
        pb: PrimeBroker,
        period_days: int = 1,
    ) -> Decimal:
        """
        Calculate stock borrow cost for short positions.

        Cost = Notional * BorrowRate * (period_days / 365)

        Args:
            positions: List of positions
            pb: Prime broker with borrow rates
            period_days: Number of days for cost calculation

        Returns:
            Total borrow financing cost
        """
        total_cost = Decimal("0.0")

        for position in positions:
            if position.side == PositionSide.SHORT:
                notional = position.notional
                borrow_rate = Decimal(str(pb.get_borrow_rate(position.asset.symbol)))
                cost = (
                    notional * borrow_rate * Decimal(str(period_days)) / Decimal("365")
                )
                total_cost += cost

        return total_cost


def calculate_borrow_cost(
    positions: List[Position],
    pb: PrimeBroker,
    period_days: int = 1,
) -> Decimal:
    """Convenience function for borrow cost calculation."""
    calculator = BorrowFinancingCalculator()
    return calculator.calculate(positions, pb, period_days)

