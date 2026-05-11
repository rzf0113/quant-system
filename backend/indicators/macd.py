"""MACD indicator."""
import numpy as np
from typing import List, Dict
from .base import Indicator, register_indicator


@register_indicator
class MACD(Indicator):
    name = "MACD"
    description = "Moving Average Convergence Divergence"

    def _ema(self, prices, period):
        result = np.full(len(prices), np.nan)
        m = 2 / (period + 1)
        for i in range(len(prices)):
            result[i] = prices[i] if i == 0 else (prices[i] - result[i - 1]) * m + result[i - 1]
        return result

    def calculate(self, bars: List[Dict], fast: int = 12,
                  slow: int = 26, signal: int = 9) -> List[Dict]:
        prices = np.array([b["close"] for b in bars], dtype=float)
        ema_fast = self._ema(prices, fast)
        ema_slow = self._ema(prices, slow)
        diff = ema_fast - ema_slow
        dea = self._ema(diff, signal)
        hist = 2 * (diff - dea)

        for i, b in enumerate(bars):
            b["macd_diff"] = None if np.isnan(diff[i]) else round(diff[i], 4)
            b["macd_dea"] = None if np.isnan(dea[i]) else round(dea[i], 4)
            b["macd_hist"] = None if np.isnan(hist[i]) else round(hist[i], 4)
        return bars

    def get_params_spec(self) -> List[Dict]:
        return [{"name": "fast", "type": "int", "default": 12, "min": 2, "max": 60},
                {"name": "slow", "type": "int", "default": 26, "min": 5, "max": 120},
                {"name": "signal", "type": "int", "default": 9, "min": 2, "max": 60}]
