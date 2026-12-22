"""Domain-specific exceptions used by URIA."""


class DataValidationError(ValueError):
    """Raised when an input dataset violates the documented data contract."""
