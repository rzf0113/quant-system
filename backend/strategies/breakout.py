"""N-day high breakout strategy."""
from typing import List, Dict, Optional
from .base import Strategy, register_strategy


@register_strategy
class Breakout(Strategy):
    name = "breakout"
    description = "突破策略：价格突破N日高点买入，跌破N日低点卖出"
    params_spec = [
        {"name": "lookback", "type": "int", "default": 20, "min": 5, "max": 120},
        {"name": "volume_confirm", "type": "float", "default": 1.5, "min": 1.0, "max": 5.0},
    ]

    def __init__(self, params=None):
        super().__init__(params)
        self.lookback = int(params.get("lookback", 20)) if params else 20
        self.vol_pct = float(params.get("volume_confirm", 1.5)) if params else 1.5

    def on_bar(self, code: str, bar: Dict, bars: List[Dict]) -> Optional[Dict]:
        if len(bars) < self.lookback + 1:
            return None

        window = bars[-(self.lookback + 1):-1]
        high_max = max(b["high"] for b in window)
        low_min = min(b["low"] for b in window)
        avg_vol = sum(b.get("volume", 0) or 0 for b in window) / self.lookback

        price = bar["close"]
        volume = bar.get("volume", 0) or 0

        if self._position <= 0 and price > high_max and volume > avg_vol * self.vol_pct:
            shares = int(self._cash * 0.95 / price / 100) * 100
            if shares > 0:
                return {"action": "buy", "code": code, "price": price,
                        "shares": shares, "date": bar["date"]}
        elif self._position > 0 and price < low_min:
            return {"action": "sell", "code": code, "price": price,
                    "shares": self._position, "date": bar["date"]}
        return None
