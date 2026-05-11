"""Risk management utilities."""
from typing import List, Dict
import numpy as np


def max_drawdown(equity_curve: List[float]) -> Dict:
    """Calculate maximum drawdown and duration."""
    equity = np.array(equity_curve)
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / peak
    max_dd = np.min(dd)
    max_dd_idx = np.argmin(dd)
    # Recovery
    recovery = None
    for i in range(max_dd_idx, len(equity)):
        if equity[i] >= peak[max_dd_idx]:
            recovery = i
            break
    return {
        "max_drawdown_pct": round(abs(max_dd) * 100, 2),
        "max_drawdown_idx": int(max_dd_idx),
        "recovery_idx": recovery,
    }


def value_at_risk(returns: List[float], confidence: float = 0.95) -> float:
    """Calculate Value at Risk."""
    if not returns:
        return 0
    arr = np.array(returns)
    return round(abs(np.percentile(arr, (1 - confidence) * 100)), 4)


def position_limit(capital: float, max_risk_pct: float = 0.02,
                   max_positions: int = 5) -> Dict:
    """Calculate position limits."""
    return {
        "max_single_position": round(capital * max_risk_pct, 2),
        "max_total_positions": max_positions,
        "max_leverage": 1.0,
    }
