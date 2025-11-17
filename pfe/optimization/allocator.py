"""Optimizes trade allocation across multiple prime brokers."""

from decimal import Decimal
from typing import Dict, List, Optional

try:
    import pulp
    PULP_AVAILABLE = True
except ImportError:
    PULP_AVAILABLE = False

from typing import TYPE_CHECKING

from pfe.core.models import Trade, PrimeBroker, Portfolio, TotalCost
from pfe.core.exceptions import OptimizationError

if TYPE_CHECKING:
    from pfe.engine import PFEEngine


class TradeAllocator:
    """
    Optimizes allocation of trades across multiple prime brokers.

    Minimizes total cost = margin + financing + collateral costs.
    """

    def __init__(self, pbs: List[PrimeBroker]):
        """
        Initialize allocator with available prime brokers.

        Args:
            pbs: List of prime brokers
        """
        self.pbs = pbs
        self.pb_names = [pb.name for pb in pbs]

    def allocate(
        self,
        trades: List[Trade],
        cost_calculator: "PFEEngine",
        allow_partial: bool = False,
    ) -> Dict[str, List[Trade]]:
        """
        Allocate trades across PBs to minimize total cost.

        Args:
            trades: List of trades to allocate
            cost_calculator: PFEEngine instance for cost calculation
            allow_partial: Whether to allow partial allocation of trades

        Returns:
            Dictionary mapping PB name to list of allocated trades

        Raises:
            OptimizationError: If optimization fails
        """
        if not PULP_AVAILABLE:
            return self._allocate_greedy(trades, cost_calculator)

        return self._allocate_with_lp(trades, cost_calculator, allow_partial)

    def _allocate_greedy(
        self, trades: List[Trade], cost_calculator: "PFEEngine"
    ) -> Dict[str, List[Trade]]:
        """Greedy allocation: assign each trade to PB with lowest incremental cost."""
        allocation: Dict[str, List[Trade]] = {pb_name: [] for pb_name in self.pb_names}

        for trade in trades:
            best_pb = None
            best_cost = Decimal("999999999")

            for pb in self.pbs:
                # Calculate incremental cost of adding this trade
                test_allocation = {k: v[:] for k, v in allocation.items()}
                test_allocation[pb.name].append(trade)

                # Create test portfolio
                test_portfolio = Portfolio()
                for pb_name, allocated_trades in test_allocation.items():
                    for t in allocated_trades:
                        test_portfolio.add_position(t.to_position(), pb_name)

                # Calculate total cost
                total_cost = cost_calculator.calculate_total_cost(test_portfolio)

                if total_cost < best_cost:
                    best_cost = total_cost
                    best_pb = pb.name

            if best_pb:
                allocation[best_pb].append(trade)

        return allocation

    def _allocate_with_lp(
        self,
        trades: List[Trade],
        cost_calculator: "PFEEngine",
        allow_partial: bool,
    ) -> Dict[str, List[Trade]]:
        """
        Allocate using linear programming.

        This is a simplified version. A full implementation would use
        mixed-integer programming to handle discrete trade allocation.
        """
        if allow_partial:
            # Allow fractional allocation (simplified)
            return self._allocate_fractional_lp(trades, cost_calculator)
        else:
            # Integer allocation - use greedy as approximation
            return self._allocate_greedy(trades, cost_calculator)

    def _allocate_fractional_lp(
        self, trades: List[Trade], cost_calculator: "PFEEngine"
    ) -> Dict[str, List[Trade]]:
        """Fractional LP allocation (simplified - falls back to greedy)."""
        # For now, use greedy as LP formulation for discrete allocation
        # is complex and requires MIP solver
        return self._allocate_greedy(trades, cost_calculator)

