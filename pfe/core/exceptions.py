"""Custom exceptions for the PFE system."""


class PFEException(Exception):
    """Base exception for PFE system."""

    pass


class MarginCalculationError(PFEException):
    """Raised when margin calculation fails."""

    pass


class FinancingCostError(PFEException):
    """Raised when financing cost calculation fails."""

    pass


class CollateralError(PFEException):
    """Raised when collateral operations fail."""

    pass


class OptimizationError(PFEException):
    """Raised when optimization fails."""

    pass


class ValidationError(PFEException):
    """Raised when validation fails."""

    pass

