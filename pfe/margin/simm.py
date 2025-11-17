"""SIMM-style margin calculator (placeholder/extension point)."""

from decimal import Decimal
from typing import Dict, List, Optional

from pfe.core.models import Position, PrimeBroker, MarginRequirement
from pfe.margin.base import MarginCalculator
from pfe.core.exceptions import MarginCalculationError


class SimmMarginCalculator(MarginCalculator):
    """
    SIMM (Standard Initial Margin Model) calculator.

    This is a placeholder implementation. A full SIMM implementation would:
    - Calculate risk sensitivities (Greeks)
    - Aggregate by risk class (IR, FX, Equity, Commodity, Credit)
    - Apply correlation matrices
    - Calculate diversified margin

    For now, this falls back to a sophisticated haircut model.
    """

    def calculate(
        self,
        positions: List[Position],
        pb: PrimeBroker,
        scenario_shock: Optional[Dict[str, float]] = None,
    ) -> MarginRequirement:
        """
        Calculate margin using SIMM methodology (simplified).

        Currently implements a risk-weighted approach as placeholder.
        """
        if not positions:
            return MarginRequirement(
                pb_name=pb.name,
                margin_amount=pb.min_margin,
                currency="USD",
            )

        currency = positions[0].currency

        # Risk weights by asset type (simplified SIMM)
        risk_weights = {
            "equity": Decimal("0.15"),  # 15% risk weight
            "bond": Decimal("0.08"),
            "future": Decimal("0.12"),
            "option": Decimal("0.20"),
            "fx": Decimal("0.10"),
            "commodity": Decimal("0.15"),
        }

        total_margin = Decimal("0.0")
        breakdown: Dict[str, Decimal] = {}

        for position in positions:
            if position.currency != currency:
                raise MarginCalculationError(
                    f"Mixed currencies not supported: {position.currency} vs {currency}"
                )

            notional = position.notional
            asset_type = position.asset.asset_type.value
            risk_weight = risk_weights.get(asset_type, Decimal("0.15"))

            # Apply scenario shock if provided
            shock_multiplier = Decimal("1.0")
            if scenario_shock:
                shock = scenario_shock.get(asset_type, 0.0)
                shock_multiplier = Decimal("1.0") + Decimal(str(abs(shock)))

            margin = notional * risk_weight * shock_multiplier

            # For shorts, add additional margin
            if position.side.value == "short":
                margin = margin * Decimal("1.2")  # 20% add-on for shorts

            component_key = f"{position.asset.symbol}_{position.side.value}"
            breakdown[component_key] = margin
            total_margin += margin

        # Apply PB margin multiplier
        total_margin = total_margin * Decimal(str(pb.margin_multiplier))

        # Ensure minimum margin
        total_margin = max(total_margin, pb.min_margin)

        breakdown["simm_total"] = total_margin

        return MarginRequirement(
            pb_name=pb.name,
            margin_amount=total_margin,
            currency=currency,
            breakdown=breakdown,
        )

