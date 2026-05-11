"""RSI indicator."""
import numpy as np
from typing import List, Dict
from .base import Indicator, register_indicator


@register_indicator
class RSI(Indicator):
    name = "RSI"
    description = "Relative Strength Index"

    def calculate(self, bars: List[Dict], period: int = 14) -> List[Dict]:
        prices = np.array([b["close"] for b in bars], dtype=float)
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        result = np.full(len(prices), np.nan)

        avg_gain = np.mean(gains[:period]) if len(gains) >= period else 0
        avg_loss = np.mean(losses[:period]) if len(losses) >= period else 0

        for i in range(period, len(prices)):
            if avg_loss == 0:
                result[i] = 100.0
            else:
                rs = avg_gain / avg_loss
                result[i] = round(100 - (100 / (1 + rs)), 2)
            if i < len(prices) - 1:
                avg_gain = (avg_gain * (period - 1) + gains[i]) / period
                avg_loss = (avg_loss * (period - 1) + losses[i]) / period

        for i, b in enumerate(bars):
            b[f"rsi_{period}"] = None if np.isnan(result[i]) else result[i]
        return bars

    def get_params_spec(self) -> List[Dict]:
        return [{"name": "period", "type": "int", "default": 14, "min": 2, "max": 100}]
