"""Advanced collateral optimization using linear programming."""

from decimal import Decimal
from typing import Dict, List, Optional

try:
    import pulp
    PULP_AVAILABLE = True
except ImportError:
    PULP_AVAILABLE = False

from pfe.core.models import Collateral, PrimeBroker, CollateralCost
from pfe.collateral.manager import CollateralManager


class CollateralOptimizer:
    """Optimizes collateral posting using linear programming."""

    def __init__(self, manager: CollateralManager):
        """
        Initialize optimizer with collateral manager.

        Args:
            manager: CollateralManager instance
        """
        self.manager = manager

    def optimize(
        self,
        pb: PrimeBroker,
        required_margin: Decimal,
        currency: str = "USD",
    ) -> CollateralCost:
        """
        Optimize collateral posting to minimize ECC using LP.

        Falls back to greedy algorithm if pulp is not available.

        Args:
            pb: Prime broker
            required_margin: Required margin amount
            currency: Currency

        Returns:
            Optimal CollateralCost
        """
        if not PULP_AVAILABLE:
            # Fallback to greedy algorithm
            return self.manager.optimize_collateral_posting(
                pb, required_margin, currency
            )

        return self._optimize_with_lp(pb, required_margin, currency)

    def _optimize_with_lp(
        self,
        pb: PrimeBroker,
        required_margin: Decimal,
        currency: str = "USD",
    ) -> CollateralCost:
        """Optimize using linear programming."""
        eligible = self.manager.get_eligible_collateral(pb, required_margin, currency)

        if not eligible:
            return CollateralCost(
                pb_name=pb.name,
                collateral_used={},
                ecc=Decimal("0.0"),
                currency=currency,
            )

        # Create LP problem
        prob = pulp.LpProblem("CollateralOptimization", pulp.LpMinimize)

        # Decision variables: amount of each collateral to use
        collateral_vars = {}
        for i, collateral in enumerate(eligible):
            var_name = f"collateral_{i}"
            eligibility = pb.get_collateral_eligibility(collateral.asset.asset_type)
            max_value = collateral.value * Decimal(str(eligibility))
            collateral_vars[i] = pulp.LpVariable(
                var_name, lowBound=0, upBound=float(max_value), cat="Continuous"
            )

        # Objective: minimize ECC
        ecc_terms = []
        for i, collateral in enumerate(eligible):
            asset_type = collateral.asset.asset_type
            eligibility = pb.get_collateral_eligibility(asset_type)
            if eligibility > 0:
                # ECC contribution = (amount / eligibility) * funding_rate
                funding_rate = 0.02  # Default
                cost_coeff = funding_rate / float(eligibility)
                ecc_terms.append(cost_coeff * collateral_vars[i])

        prob += pulp.lpSum(ecc_terms)

        # Constraint: total collateral value >= required margin
        prob += (
            pulp.lpSum([collateral_vars[i] for i in range(len(eligible))])
            >= float(required_margin)
        )

        # Solve
        prob.solve(pulp.PULP_CBC_CMD(msg=0))

        # Extract solution
        collateral_used: Dict[str, Decimal] = {}
        for i, collateral in enumerate(eligible):
            amount = Decimal(str(collateral_vars[i].varValue))
            if amount > 0:
                asset_type = collateral.asset.asset_type.value
                collateral_used[asset_type] = (
                    collateral_used.get(asset_type, Decimal("0.0")) + amount
                )

        ecc = self.manager.calculate_ecc(collateral_used, pb)

        return CollateralCost(
            pb_name=pb.name,
            collateral_used=collateral_used,
            ecc=ecc,
            currency=currency,
        )

