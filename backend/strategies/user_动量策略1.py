"""User-defined strategy: 动量策略1"""
from typing import List, Dict, Optional
from .base import Strategy, register_strategy

@register_strategy
class 动量策略1(Strategy):
    name = "动量策略1"
    description = "动量策略1 (forked from momentum)"
    params_spec = [{'name': 'lookback', 'type': 'int', 'default': 20, 'min': 5, 'max': 120}, {'name': 'entry_threshold', 'type': 'float', 'default': 0.05, 'min': 0.01, 'max': 0.5}, {'name': 'exit_threshold', 'type': 'float', 'default': -0.02, 'min': -0.2, 'max': 0}]

@register_strategy
class Momentum(Strategy):
    name = "momentum"
    description = "动量策略：N日涨幅超过阈值买入，低于阈值卖出"
    params_spec = [
        {"name": "lookback", "type": "int", "default": 20, "min": 5, "max": 120},
        {"name": "entry_threshold", "type": "float", "default": 0.05, "min": 0.01, "max": 0.5},
        {"name": "exit_threshold", "type": "float", "default": -0.02, "min": -0.2, "max": 0},
    ]

    def __init__(self, params=None):
        super().__init__(params)
        self.lookback = int(params.get("lookback", 20)) if params else 20
        self.entry_thr = float(params.get("entry_threshold", 0.05)) if params else 0.05
        self.exit_thr = float(params.get("exit_threshold", -0.02)) if params else -0.02

    def on_bar(self, code: str, bar: Dict, bars: List[Dict]) -> Optional[Dict]:
        if len(bars) < self.lookback + 1:
            return None

        entry_price = bars[-(self.lookback + 1)]["close"]
        current_price = bar["close"]
        ret = current_price / entry_price - 1

        if self._position <= 0 and ret > self.entry_thr:
            shares = int(self._cash * 0.95 / bar["close"] / 100) * 100
            if shares > 0:
                return {"action": "buy", "code": code, "price": current_price,
                        "shares": shares, "date": bar["date"]}
        elif self._position > 0 and ret < self.exit_thr:
            return {"action": "sell", "code": code, "price": current_price,
                    "shares": self._position, "date": bar["date"]}
        return None
