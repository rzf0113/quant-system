"""Dual Moving Average Crossover strategy."""
from typing import List, Dict, Optional
from .base import Strategy, register_strategy
from ..indicators.base import get_indicator


@register_strategy
class MACrossOver(Strategy):
    name = "ma_crossover"
    description = "双均线交叉策略：快线上穿慢线买入，下穿卖出"
    params_spec = [
        {"name": "fast_period", "type": "int", "default": 5, "min": 2, "max": 100},
        {"name": "slow_period", "type": "int", "default": 20, "min": 5, "max": 200},
        {"name": "position_pct", "type": "float", "default": 1.0, "min": 0.1, "max": 1.0},
    ]

    def __init__(self, params=None):
        super().__init__(params)
        self.fast = int(params.get("fast_period", 5)) if params else 5
        self.slow = int(params.get("slow_period", 20)) if params else 20
        self.pct = float(params.get("position_pct", 1.0)) if params else 1.0
        self._prev_fast = None
        self._prev_slow = None

    def setup(self, capital: float, bars_cache: Dict[str, List[Dict]]):
        super().setup(capital, bars_cache)
        self._prev_fast = None
        self._prev_slow = None

    def on_bar(self, code: str, bar: Dict, bars: List[Dict]) -> Optional[Dict]:
        sma = get_indicator("SMA")
        enriched = sma.calculate(bars, period=self.fast)
        enriched = sma.calculate(enriched, period=self.slow)

        fast_key = f"sma_{self.fast}"
        slow_key = f"sma_{self.slow}"
        fast_val = bar.get(fast_key)
        slow_val = bar.get(slow_key)

        if fast_val is None or slow_val is None:
            self._prev_fast = fast_val
            self._prev_slow = slow_val
            return None

        signal = None
        if self._prev_fast is not None and self._prev_slow is not None:
            # Golden cross
            if self._prev_fast <= self._prev_slow and fast_val > slow_val:
                if self._position <= 0:
                    shares = int(self._cash * self.pct / bar["close"] / 100) * 100
                    if shares > 0:
                        signal = {"action": "buy", "code": code,
                                  "price": bar["close"], "shares": shares,
                                  "date": bar["date"]}
            # Death cross
            elif self._prev_fast >= self._prev_slow and fast_val < slow_val:
                if self._position > 0:
                    signal = {"action": "sell", "code": code,
                              "price": bar["close"], "shares": self._position,
                              "date": bar["date"]}

        self._prev_fast = fast_val
        self._prev_slow = slow_val
        return signal
