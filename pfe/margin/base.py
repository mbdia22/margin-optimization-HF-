"""Base margin calculator interface."""

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Dict, List, Optional

from pfe.core.models import Position, PrimeBroker, MarginRequirement
from pfe.core.exceptions import MarginCalculationError


class MarginCalculator(ABC):
    """Abstract base class for margin calculators."""

    @abstractmethod
    def calculate(
        self,
        positions: List[Position],
        pb: PrimeBroker,
        scenario_shock: Optional[Dict[str, float]] = None,
    ) -> MarginRequirement:
        """
        Calculate margin requirement for positions at a prime broker.

        Args:
            positions: List of positions
            pb: Prime broker with margin rules
            scenario_shock: Optional scenario shocks (e.g., {"equity": 0.15} for 15% equity shock)

        Returns:
            MarginRequirement object

        Raises:
            MarginCalculationError: If calculation fails
        """
        pass

    @staticmethod
    def create_calculator(pb: PrimeBroker) -> "MarginCalculator":
        """
        Factory method to create appropriate calculator based on PB margin model.

        Args:
            pb: Prime broker

        Returns:
            Appropriate MarginCalculator instance
        """
        from pfe.margin.haircut import HaircutMarginCalculator
        from pfe.margin.span import SpanMarginCalculator
        from pfe.margin.simm import SimmMarginCalculator

        model = pb.margin_model.lower()
        if model == "haircut":
            return HaircutMarginCalculator()
        elif model == "span":
            return SpanMarginCalculator()
        elif model == "simm":
            return SimmMarginCalculator()
        else:
            raise MarginCalculationError(f"Unknown margin model: {pb.margin_model}")

