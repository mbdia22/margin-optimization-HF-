"""Haircut-based margin calculator."""

from decimal import Decimal
from typing import Dict, List, Optional

from pfe.core.models import Position, PrimeBroker, MarginRequirement, AssetType
from pfe.margin.base import MarginCalculator
from pfe.core.exceptions import MarginCalculationError


class HaircutMarginCalculator(MarginCalculator):
    """Calculates margin using haircut methodology."""

    def calculate(
        self,
        positions: List[Position],
        pb: PrimeBroker,
        scenario_shock: Optional[Dict[str, float]] = None,
    ) -> MarginRequirement:
        """
        Calculate margin using haircut method.

        Margin = Notional * Haircut%
        For shorts: margin = abs(notional) * (1 + haircut%)
        """
        if not positions:
            return MarginRequirement(
                pb_name=pb.name,
                margin_amount=pb.min_margin,
                currency=positions[0].currency if positions else "USD",
            )

        currency = positions[0].currency
        breakdown: Dict[str, Decimal] = {}
        total_margin = Decimal("0.0")

        for position in positions:
            if position.currency != currency:
                raise MarginCalculationError(
                    f"Mixed currencies not supported: {position.currency} vs {currency}"
                )

            notional = position.notional
            asset_type = position.asset.asset_type
            haircut = Decimal(str(pb.get_haircut(asset_type)))

            # Apply scenario shock if provided
            shock_multiplier = Decimal("1.0")
            if scenario_shock:
                shock = scenario_shock.get(asset_type.value, 0.0)
                if position.side.value == "long":
                    shock_multiplier = Decimal("1.0") + Decimal(str(shock))
                else:  # short
                    shock_multiplier = Decimal("1.0") + Decimal(str(shock))

            if position.side.value == "long":
                margin = notional * haircut * shock_multiplier
            else:  # short
                margin = notional * (Decimal("1.0") + haircut) * shock_multiplier

            component_key = f"{position.asset.symbol}_{position.side.value}"
            breakdown[component_key] = margin
            total_margin += margin

        # Apply PB margin multiplier
        total_margin = total_margin * Decimal(str(pb.margin_multiplier))

        # Ensure minimum margin
        total_margin = max(total_margin, pb.min_margin)

        return MarginRequirement(
            pb_name=pb.name,
            margin_amount=total_margin,
            currency=currency,
            breakdown=breakdown,
        )

