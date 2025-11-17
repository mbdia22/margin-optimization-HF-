"""Main PFE Engine orchestrator."""

from decimal import Decimal
from typing import Dict, List, Optional

from pfe.core.models import (
    Portfolio,
    PrimeBroker,
    Position,
    MarginRequirement,
    FinancingCost,
    CollateralCost,
    TotalCost,
    Collateral,
)
from pfe.margin.base import MarginCalculator
from pfe.financing.repo import RepoFinancingCalculator
from pfe.financing.borrow import BorrowFinancingCalculator
from pfe.financing.opportunity import OpportunityCostCalculator
from pfe.collateral.manager import CollateralManager
from pfe.collateral.optimizer import CollateralOptimizer
from pfe.core.exceptions import PFEException


class PFEEngine:
    """
    Main Portfolio Finance & Treasury Optimisation Engine.

    Orchestrates margin calculation, financing costs, and collateral management.
    """

    def __init__(
        self,
        pbs: List[PrimeBroker],
        collateral_inventory: Optional[List[Collateral]] = None,
    ):
        """
        Initialize PFE engine.

        Args:
            pbs: List of prime brokers
            collateral_inventory: Optional collateral inventory
        """
        self.pbs = {pb.name: pb for pb in pbs}
        self.collateral_manager = None
        self.collateral_optimizer = None

        if collateral_inventory:
            self.collateral_manager = CollateralManager(collateral_inventory)
            self.collateral_optimizer = CollateralOptimizer(self.collateral_manager)

        # Initialize calculators
        self.repo_calculator = RepoFinancingCalculator()
        self.borrow_calculator = BorrowFinancingCalculator()
        self.opportunity_calculator = OpportunityCostCalculator()

    def calculate_margin(
        self,
        positions: List[Position],
        pb_name: str,
        scenario_shock: Optional[Dict[str, float]] = None,
    ) -> MarginRequirement:
        """
        Calculate margin requirement for positions at a PB.

        Args:
            positions: List of positions
            pb_name: Prime broker name
            scenario_shock: Optional scenario shocks

        Returns:
            MarginRequirement
        """
        if pb_name not in self.pbs:
            raise PFEException(f"Unknown prime broker: {pb_name}")

        pb = self.pbs[pb_name]
        calculator = MarginCalculator.create_calculator(pb)
        return calculator.calculate(positions, pb, scenario_shock)

    def calculate_financing_cost(
        self,
        positions: List[Position],
        pb_name: str,
        margin_requirement: MarginRequirement,
        period_days: int = 1,
    ) -> FinancingCost:
        """
        Calculate financing costs for positions.

        Args:
            positions: List of positions
            pb_name: Prime broker name
            margin_requirement: Margin requirement
            period_days: Period in days

        Returns:
            FinancingCost
        """
        if pb_name not in self.pbs:
            raise PFEException(f"Unknown prime broker: {pb_name}")

        pb = self.pbs[pb_name]

        repo_cost = self.repo_calculator.calculate(positions, pb, period_days)
        borrow_cost = self.borrow_calculator.calculate(positions, pb, period_days)
        haircut_funding = self.opportunity_calculator.calculate_haircut_funding_cost(
            positions, pb, period_days=period_days
        )
        opportunity_cost = self.opportunity_calculator.calculate(
            margin_requirement, period_days=period_days
        )

        currency = positions[0].currency if positions else "USD"

        return FinancingCost(
            pb_name=pb_name,
            repo_cost=repo_cost,
            borrow_cost=borrow_cost,
            haircut_funding_cost=haircut_funding,
            opportunity_cost=opportunity_cost,
            currency=currency,
            period_days=period_days,
        )

    def calculate_collateral_cost(
        self,
        pb_name: str,
        required_margin: Decimal,
        currency: str = "USD",
    ) -> CollateralCost:
        """
        Calculate optimal collateral cost.

        Args:
            pb_name: Prime broker name
            required_margin: Required margin amount
            currency: Currency

        Returns:
            CollateralCost
        """
        if pb_name not in self.pbs:
            raise PFEException(f"Unknown prime broker: {pb_name}")

        pb = self.pbs[pb_name]

        if self.collateral_optimizer:
            return self.collateral_optimizer.optimize(pb, required_margin, currency)
        elif self.collateral_manager:
            return self.collateral_manager.optimize_collateral_posting(
                pb, required_margin, currency
            )
        else:
            # No collateral - return zero cost
            return CollateralCost(
                pb_name=pb_name,
                collateral_used={},
                ecc=Decimal("0.0"),
                currency=currency,
            )

    def calculate_pb_cost(
        self,
        positions: List[Position],
        pb_name: str,
        scenario_shock: Optional[Dict[str, float]] = None,
        period_days: int = 1,
    ) -> TotalCost:
        """
        Calculate total cost for a PB.

        Args:
            positions: List of positions
            pb_name: Prime broker name
            scenario_shock: Optional scenario shocks
            period_days: Period in days

        Returns:
            TotalCost
        """
        margin = self.calculate_margin(positions, pb_name, scenario_shock)
        financing = self.calculate_financing_cost(
            positions, pb_name, margin, period_days
        )
        collateral = self.calculate_collateral_cost(
            pb_name, margin.margin_amount, margin.currency
        )

        return TotalCost(
            pb_name=pb_name,
            margin=margin,
            financing=financing,
            collateral=collateral,
            currency=margin.currency,
        )

    def calculate_total_cost(self, portfolio: Portfolio) -> Decimal:
        """
        Calculate total cost across all PBs in portfolio.

        Args:
            portfolio: Portfolio with PB allocations

        Returns:
            Total cost
        """
        total = Decimal("0.0")

        for pb_name in portfolio.pb_allocations:
            positions = portfolio.get_positions_by_pb(pb_name)
            if positions:
                pb_cost = self.calculate_pb_cost(positions, pb_name)
                total += pb_cost.total

        return total

    def stress_test(
        self,
        portfolio: Portfolio,
        scenarios: List[Dict[str, float]],
    ) -> Dict[str, Dict[str, Decimal]]:
        """
        Perform stress testing on portfolio.

        Args:
            portfolio: Portfolio to stress test
            scenarios: List of scenario shocks

        Returns:
            Dictionary mapping scenario name to cost breakdown
        """
        results: Dict[str, Dict[str, Decimal]] = {}

        # Baseline
        baseline_cost = self.calculate_total_cost(portfolio)
        results["baseline"] = {"total_cost": baseline_cost}

        # Stress scenarios
        for i, scenario in enumerate(scenarios):
            scenario_name = f"scenario_{i+1}"
            scenario_costs: Dict[str, Decimal] = {}

            for pb_name in portfolio.pb_allocations:
                positions = portfolio.get_positions_by_pb(pb_name)
                if positions:
                    pb_cost = self.calculate_pb_cost(positions, pb_name, scenario)
                    scenario_costs[pb_name] = pb_cost.total

            total_scenario_cost = sum(scenario_costs.values())
            scenario_costs["total"] = total_scenario_cost
            scenario_costs["delta"] = total_scenario_cost - baseline_cost

            results[scenario_name] = scenario_costs

        return results

