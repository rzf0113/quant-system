"""Mean reversion strategy using Bollinger Bands."""
from typing import List, Dict, Optional
from .base import Strategy, register_strategy
from ..indicators.base import get_indicator


@register_strategy
class MeanReversion(Strategy):
    name = "mean_reversion"
    description = "均值回复策略：价格触及布林带下轨买入，触及上轨卖出"
    params_spec = [
        {"name": "period", "type": "int", "default": 20, "min": 5, "max": 100},
        {"name": "std_dev", "type": "float", "default": 2.0, "min": 1.0, "max": 4.0},
    ]

    def __init__(self, params=None):
        super().__init__(params)
        self.period = int(params.get("period", 20)) if params else 20
        self.std = float(params.get("std_dev", 2.0)) if params else 2.0

    def on_bar(self, code: str, bar: Dict, bars: List[Dict]) -> Optional[Dict]:
        if len(bars) < self.period:
            return None

        boll = get_indicator("BOLL")
        enriched = boll.calculate(bars, period=self.period, std_dev=self.std)
        current = enriched[-1]
        upper = current["boll_up"]
        lower = current["boll_low"]
        mid = current["boll_mid"]

        if upper is None or lower is None:
            return None

        price = bar["close"]

        if self._position <= 0 and price <= lower:
            shares = int(self._cash * 0.95 / price / 100) * 100
            if shares > 0:
                return {"action": "buy", "code": code, "price": price,
                        "shares": shares, "date": bar["date"]}
        elif self._position > 0 and price >= upper:
            return {"action": "sell", "code": code, "price": price,
                    "shares": self._position, "date": bar["date"]}
        return None
