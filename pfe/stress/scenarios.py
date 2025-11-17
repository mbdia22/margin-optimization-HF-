"""Scenario generation for stress testing."""

from typing import Dict, List


class ScenarioGenerator:
    """Generates stress test scenarios."""

    @staticmethod
    def equity_crash(severity: float = 0.20) -> Dict[str, float]:
        """
        Generate equity crash scenario.

        Args:
            severity: Crash severity (e.g., 0.20 = 20% drop)

        Returns:
            Scenario dictionary
        """
        return {"equity": -severity}

    @staticmethod
    def equity_rally(severity: float = 0.20) -> Dict[str, float]:
        """Generate equity rally scenario."""
        return {"equity": severity}

    @staticmethod
    def bond_crisis(severity: float = 0.10) -> Dict[str, float]:
        """Generate bond crisis scenario."""
        return {"bond": -severity}

    @staticmethod
    def commodity_shock(severity: float = 0.15) -> Dict[str, float]:
        """Generate commodity shock scenario."""
        return {"commodity": severity}

    @staticmethod
    def market_crash() -> Dict[str, float]:
        """Generate broad market crash scenario."""
        return {
            "equity": -0.25,
            "bond": -0.10,
            "commodity": -0.15,
        }

    @staticmethod
    def custom(**shocks: float) -> Dict[str, float]:
        """
        Generate custom scenario.

        Args:
            **shocks: Asset type -> shock value

        Returns:
            Scenario dictionary
        """
        return shocks


def generate_default_scenarios() -> List[Dict[str, float]]:
    """
    Generate default stress test scenarios.

    Returns:
        List of scenario dictionaries
    """
    generator = ScenarioGenerator()
    return [
        generator.equity_crash(0.15),
        generator.equity_crash(0.25),
        generator.equity_rally(0.15),
        generator.bond_crisis(0.10),
        generator.market_crash(),
    ]

