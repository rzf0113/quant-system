"""Moving Average indicators."""
import numpy as np
from typing import List, Dict
from .base import Indicator, register_indicator


@register_indicator
class SMA(Indicator):
    name = "SMA"
    description = "Simple Moving Average"

    def calculate(self, bars: List[Dict], period: int = 20) -> List[Dict]:
        prices = np.array([b["close"] for b in bars], dtype=float)
        result = np.full(len(prices), np.nan)
        for i in range(period - 1, len(prices)):
            result[i] = np.mean(prices[i - period + 1: i + 1])
        for i, b in enumerate(bars):
            b[f"sma_{period}"] = None if np.isnan(result[i]) else round(result[i], 2)
        return bars

    def get_params_spec(self) -> List[Dict]:
        return [{"name": "period", "type": "int", "default": 20, "min": 2, "max": 200}]


@register_indicator
class EMA(Indicator):
    name = "EMA"
    description = "Exponential Moving Average"

    def calculate(self, bars: List[Dict], period: int = 20) -> List[Dict]:
        prices = np.array([b["close"] for b in bars], dtype=float)
        result = np.full(len(prices), np.nan)
        multiplier = 2 / (period + 1)
        for i in range(len(prices)):
            if i == 0:
                result[i] = prices[i]
            else:
                result[i] = (prices[i] - result[i - 1]) * multiplier + result[i - 1]
        for i, b in enumerate(bars):
            b[f"ema_{period}"] = None if np.isnan(result[i]) else round(result[i], 2)
        return bars

    def get_params_spec(self) -> List[Dict]:
        return [{"name": "period", "type": "int", "default": 20, "min": 2, "max": 200}]
