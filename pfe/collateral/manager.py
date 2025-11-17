"""Collateral inventory and eligibility management."""

from decimal import Decimal
from typing import Dict, List, Optional

from pfe.core.models import Collateral, PrimeBroker, AssetType, CollateralCost


class CollateralManager:
    """Manages collateral inventory and eligibility."""

    def __init__(self, inventory: List[Collateral]):
        """
        Initialize collateral manager with inventory.

        Args:
            inventory: List of available collateral
        """
        self.inventory = inventory
        self._inventory_by_type: Dict[str, List[Collateral]] = {}
        self._build_index()

    def _build_index(self) -> None:
        """Build index of collateral by asset type."""
        self._inventory_by_type = {}
        for collateral in self.inventory:
            asset_type = collateral.asset.asset_type.value
            if asset_type not in self._inventory_by_type:
                self._inventory_by_type[asset_type] = []
            self._inventory_by_type[asset_type].append(collateral)

    def get_eligible_collateral(
        self, pb: PrimeBroker, required_amount: Decimal, currency: str = "USD"
    ) -> List[Collateral]:
        """
        Get eligible collateral for a PB based on eligibility rules.

        Args:
            pb: Prime broker
            required_amount: Required collateral amount
            currency: Currency of required amount

        Returns:
            List of eligible collateral
        """
        eligible = []

        for collateral in self.inventory:
            asset_type = collateral.asset.asset_type
            eligibility = pb.get_collateral_eligibility(asset_type)

            if eligibility > 0:
                # Convert to required currency (simplified - assumes same currency)
                if collateral.currency == currency:
                    eligible.append(collateral)

        return eligible

    def calculate_ecc(
        self,
        collateral_used: Dict[str, Decimal],
        pb: PrimeBroker,
        funding_rate: Optional[float] = None,
    ) -> Decimal:
        """
        Calculate Effective Collateral Cost (ECC).

        ECC represents the opportunity cost of posting collateral.

        Args:
            collateral_used: Dictionary of asset_type -> amount used
            pb: Prime broker
            funding_rate: Funding rate for opportunity cost

        Returns:
            Effective Collateral Cost
        """
        if funding_rate is None:
            funding_rate = 0.02  # Default 2%

        total_ecc = Decimal("0.0")

        for asset_type_str, amount in collateral_used.items():
            asset_type = AssetType(asset_type_str)
            eligibility = pb.get_collateral_eligibility(asset_type)

            # Effective amount = posted amount / eligibility
            if eligibility > 0:
                effective_amount = amount / Decimal(str(eligibility))
            else:
                effective_amount = amount

            # ECC = effective_amount * funding_rate
            ecc = effective_amount * Decimal(str(funding_rate)) / Decimal("365")
            total_ecc += ecc

        return total_ecc

    def optimize_collateral_posting(
        self,
        pb: PrimeBroker,
        required_margin: Decimal,
        currency: str = "USD",
    ) -> CollateralCost:
        """
        Optimize collateral posting to minimize ECC.

        Simple greedy algorithm: prefer highest eligibility collateral first.

        Args:
            pb: Prime broker
            required_margin: Required margin amount
            currency: Currency

        Returns:
            CollateralCost with optimal posting
        """
        eligible = self.get_eligible_collateral(pb, required_margin, currency)

        # Sort by eligibility (highest first)
        eligible.sort(
            key=lambda c: pb.get_collateral_eligibility(c.asset.asset_type),
            reverse=True,
        )

        collateral_used: Dict[str, Decimal] = {}
        remaining = required_margin

        for collateral in eligible:
            if remaining <= 0:
                break

            asset_type = collateral.asset.asset_type.value
            eligibility = pb.get_collateral_eligibility(collateral.asset.asset_type)
            collateral_value = collateral.value * Decimal(str(eligibility))

            if collateral_value > 0:
                used = min(collateral_value, remaining)
                collateral_used[asset_type] = (
                    collateral_used.get(asset_type, Decimal("0.0")) + used
                )
                remaining -= used

        ecc = self.calculate_ecc(collateral_used, pb)

        return CollateralCost(
            pb_name=pb.name,
            collateral_used=collateral_used,
            ecc=ecc,
            currency=currency,
        )

