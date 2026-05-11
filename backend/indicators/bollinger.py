"""Bollinger Bands indicator."""
import numpy as np
from typing import List, Dict
from .base import Indicator, register_indicator


@register_indicator
class BollingerBands(Indicator):
    name = "BOLL"
    description = "Bollinger Bands"

    def calculate(self, bars: List[Dict], period: int = 20,
                  std_dev: float = 2.0) -> List[Dict]:
        prices = np.array([b["close"] for b in bars], dtype=float)
        for i in range(len(bars)):
            if i < period - 1:
                bars[i]["boll_mid"] = None
                bars[i]["boll_up"] = None
                bars[i]["boll_low"] = None
                continue
            window = prices[i - period + 1: i + 1]
            mid = np.mean(window)
            std = np.std(window, ddof=1)
            bars[i]["boll_mid"] = round(mid, 2)
            bars[i]["boll_up"] = round(mid + std_dev * std, 2)
            bars[i]["boll_low"] = round(mid - std_dev * std, 2)
        return bars

    def get_params_spec(self) -> List[Dict]:
        return [{"name": "period", "type": "int", "default": 20, "min": 2, "max": 200},
                {"name": "std_dev", "type": "float", "default": 2.0, "min": 0.5, "max": 5.0}]
