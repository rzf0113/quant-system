"""Data cleaning utilities for price data."""
import numpy as np
import pandas as pd
from typing import List, Dict


def clean_bars(bars: List[Dict]) -> List[Dict]:
    """Clean price data: remove invalid rows, fill gaps."""
    if not bars:
        return bars

    df = pd.DataFrame(bars)
    df = df.sort_values("date")

    # Remove rows with zero/negative prices
    for col in ["open", "high", "low", "close"]:
        df = df[df[col] > 0]

    # Ensure high >= low
    df["high"] = df[["high", "low"]].max(axis=1)
    df["low"] = df[["high", "low"]].min(axis=1)

    # Forward-fill missing volume
    df["volume"] = df["volume"].replace(0, np.nan).ffill().fillna(0)

    return df.to_dict("records")


def adjust_forward(prices: List[Dict], factor: float) -> List[Dict]:
    """Apply forward adjustment factor to prices."""
    if not prices or factor <= 0:
        return prices
    for p in prices:
        p["open"] = round(p["open"] * factor, 2)
        p["high"] = round(p["high"] * factor, 2)
        p["low"] = round(p["low"] * factor, 2)
        p["close"] = round(p["close"] * factor, 2)
    return prices
