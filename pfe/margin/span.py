"""SPAN-like scenario-based margin calculator."""

from decimal import Decimal
from typing import Dict, List, Optional

from pfe.core.models import Position, PrimeBroker, MarginRequirement, AssetType
from pfe.margin.base import MarginCalculator
from pfe.core.exceptions import MarginCalculationError


class SpanMarginCalculator(MarginCalculator):
    """
    SPAN-like margin calculator using scenario analysis.

    Evaluates portfolio under multiple scenarios and takes the maximum loss.
    """

    DEFAULT_SCENARIOS = {
        "equity": {
            "up_1": 0.10,  # 10% up
            "down_1": -0.10,  # 10% down
            "up_2": 0.20,  # 20% up
            "down_2": -0.20,  # 20% down
        },
        "bond": {
            "up_1": 0.05,
            "down_1": -0.05,
            "up_2": 0.10,
            "down_2": -0.10,
        },
        "future": {
            "up_1": 0.15,
            "down_1": -0.15,
        },
    }

    def calculate(
        self,
        positions: List[Position],
        pb: PrimeBroker,
        scenario_shock: Optional[Dict[str, float]] = None,
    ) -> MarginRequirement:
        """
        Calculate margin using SPAN methodology.

        Evaluates portfolio under multiple scenarios and takes worst-case loss.
        """
        if not positions:
            return MarginRequirement(
                pb_name=pb.name,
                margin_amount=pb.min_margin,
                currency="USD",
            )

        currency = positions[0].currency

        # Generate scenarios
        scenarios = self._generate_scenarios(positions, scenario_shock)

        # Evaluate portfolio under each scenario
        max_loss = Decimal("0.0")
        worst_scenario = None

        for scenario_name, scenario_shocks in scenarios.items():
            loss = self._evaluate_scenario(positions, scenario_shocks)
            if loss > max_loss:
                max_loss = loss
                worst_scenario = scenario_name

        # Add base haircut margin as floor
        base_margin = self._calculate_base_margin(positions, pb)
        total_margin = max(max_loss, base_margin)

        # Apply PB margin multiplier
        total_margin = total_margin * Decimal(str(pb.margin_multiplier))

        # Ensure minimum margin
        total_margin = max(total_margin, pb.min_margin)

        breakdown = {
            "span_scenario": max_loss,
            "base_haircut": base_margin,
            "worst_scenario": Decimal("0.0"),  # Placeholder
        }

        return MarginRequirement(
            pb_name=pb.name,
            margin_amount=total_margin,
            currency=currency,
            breakdown=breakdown,
        )

    def _generate_scenarios(
        self,
        positions: List[Position],
        custom_shock: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Dict[str, float]]:
        """Generate scenario shocks for SPAN calculation."""
        scenarios: Dict[str, Dict[str, float]] = {}

        # Use custom shock if provided, otherwise use defaults
        if custom_shock:
            scenarios["custom"] = custom_shock
        else:
            # Generate scenarios based on asset types in portfolio
            asset_types = {pos.asset.asset_type for pos in positions}
            for asset_type in asset_types:
                if asset_type.value in self.DEFAULT_SCENARIOS:
                    for scenario_name, shock in self.DEFAULT_SCENARIOS[
                        asset_type.value
                    ].items():
                        full_name = f"{asset_type.value}_{scenario_name}"
                        scenarios[full_name] = {asset_type.value: shock}

        return scenarios

    def _evaluate_scenario(
        self, positions: List[Position], shocks: Dict[str, float]
    ) -> Decimal:
        """Evaluate portfolio loss under a scenario."""
        total_loss = Decimal("0.0")

        for position in positions:
            asset_type = position.asset.asset_type.value
            shock = shocks.get(asset_type, 0.0)

            # Calculate P&L impact
            notional = position.notional
            if position.side.value == "long":
                # Long position loses value when price goes down
                loss = notional * Decimal(str(abs(min(0, shock))))
            else:  # short
                # Short position loses value when price goes up
                loss = notional * Decimal(str(abs(max(0, shock))))

            total_loss += loss

        return total_loss

    def _calculate_base_margin(
        self, positions: List[Position], pb: PrimeBroker
    ) -> Decimal:
        """Calculate base haircut margin as floor."""
        from pfe.margin.haircut import HaircutMarginCalculator

        haircut_calc = HaircutMarginCalculator()
        margin_req = haircut_calc.calculate(positions, pb)
        return margin_req.margin_amount

