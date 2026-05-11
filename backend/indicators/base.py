"""Base indicator class with registration."""
from abc import ABC, abstractmethod
from typing import List, Dict


class Indicator(ABC):
    """Abstract base for all technical indicators."""

    name: str = ""
    description: str = ""

    @abstractmethod
    def calculate(self, bars: List[Dict], **params) -> List[Dict]:
        """Calculate indicator values for each bar.

        Args:
            bars: OHLCV data sorted by date ascending
            **params: Indicator-specific parameters

        Returns:
            bars with indicator values added
        """
        ...

    def get_params_spec(self) -> List[Dict]:
        """Return parameter definitions for UI auto-form generation."""
        return []


_INDICATOR_REGISTRY: dict = {}


def register_indicator(cls):
    """Decorator to register an indicator class."""
    inst = cls()
    _INDICATOR_REGISTRY[inst.name] = cls
    return cls


def get_indicator(name: str) -> Indicator:
    cls = _INDICATOR_REGISTRY.get(name)
    if cls:
        return cls()
    raise KeyError(f"Unknown indicator: {name}")


def list_indicators() -> List[str]:
    return list(_INDICATOR_REGISTRY.keys())
