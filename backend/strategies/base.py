"""Strategy base class and registry."""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from datetime import date


class Strategy(ABC):
    """Base class for all trading strategies."""

    name: str = ""
    description: str = ""
    params_spec: List[Dict] = []

    def __init__(self, params: Optional[Dict] = None):
        self.params = params or {}
        self._position = 0  # current position: 0 (flat), >0 (long shares)
        self._cash = 0.0
        self._capital = 0.0

    def setup(self, capital: float, bars_cache: Dict[str, List[Dict]]):
        """Initialize strategy before backtest."""
        self._cash = capital
        self._capital = capital
        self._position = 0

    def on_bar(self, code: str, bar: Dict, bars: List[Dict]) -> Optional[Dict]:
        """Called on each bar. Return a trade signal dict or None.

        Signal format:
            {"action": "buy"/"sell", "code": str, "price": float,
             "shares": float, "date": date}
        """
        return None

    def on_trade(self, trade: Dict):
        """Called after a trade is executed."""
        pass

    @property
    def position(self) -> int:
        return self._position

    @position.setter
    def position(self, val):
        self._position = val

    @property
    def cash(self) -> float:
        return self._cash

    @cash.setter
    def cash(self, val):
        self._cash = val


_STRATEGY_REGISTRY: dict = {}


def register_strategy(cls):
    """Decorator to register a strategy."""
    name = getattr(cls, "name", cls.__name__)
    _STRATEGY_REGISTRY[name] = cls
    return cls


def get_strategy(name: str, params: Optional[Dict] = None) -> Strategy:
    cls = _STRATEGY_REGISTRY.get(name)
    if not cls:
        raise KeyError(f"Unknown strategy: {name}")
    return cls(params=params)


def list_strategies() -> List[str]:
    return list(_STRATEGY_REGISTRY.keys())


def get_strategy_info(name: str) -> Dict:
    cls = _STRATEGY_REGISTRY.get(name)
    if not cls:
        return {}
    inst = cls()
    return {"name": inst.name, "description": inst.description,
            "params_spec": inst.params_spec}
