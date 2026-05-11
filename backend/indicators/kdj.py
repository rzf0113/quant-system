"""KDJ indicator (Chinese market version of Stochastic Oscillator)."""
import numpy as np
from typing import List, Dict
from .base import Indicator, register_indicator


@register_indicator
class KDJ(Indicator):
    name = "KDJ"
    description = "KDJ Stochastic Oscillator (Chinese version)"

    def calculate(self, bars: List[Dict], period: int = 9,
                  k_smooth: int = 3, d_smooth: int = 3) -> List[Dict]:
        n = len(bars)
        k_vals = np.full(n, np.nan)
        d_vals = np.full(n, np.nan)
        j_vals = np.full(n, np.nan)

        for i in range(period - 1, n):
            high_max = max(b["high"] for b in bars[i - period + 1: i + 1])
            low_min = min(b["low"] for b in bars[i - period + 1: i + 1])
            close = bars[i]["close"]

            if high_max == low_min:
                rsv = 50
            else:
                rsv = (close - low_min) / (high_max - low_min) * 100

            if i == period - 1:
                k_vals[i] = rsv
                d_vals[i] = rsv
            else:
                k_vals[i] = (2 / 3) * k_vals[i - 1] + (1 / 3) * rsv
                d_vals[i] = (2 / 3) * d_vals[i - 1] + (1 / 3) * k_vals[i]
            j_vals[i] = 3 * k_vals[i] - 2 * d_vals[i]

        for i, b in enumerate(bars):
            b["kdj_k"] = None if np.isnan(k_vals[i]) else round(k_vals[i], 2)
            b["kdj_d"] = None if np.isnan(d_vals[i]) else round(d_vals[i], 2)
            b["kdj_j"] = None if np.isnan(j_vals[i]) else round(j_vals[i], 2)
        return bars

    def get_params_spec(self) -> List[Dict]:
        return [{"name": "period", "type": "int", "default": 9, "min": 2, "max": 60},
                {"name": "k_smooth", "type": "int", "default": 3, "min": 1, "max": 10},
                {"name": "d_smooth", "type": "int", "default": 3, "min": 1, "max": 10}]
