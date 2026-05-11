"""Position sizing utilities."""
import math


def fixed_ratio(capital: float, price: float, ratio: float = 0.25) -> int:
    """Allocate a fixed ratio of capital to a position."""
    amount = capital * ratio
    shares = int(amount / price / 100) * 100
    return max(shares, 0)


def kelly_criterion(win_rate: float, avg_win: float, avg_loss: float) -> float:
    """Calculate optimal Kelly fraction."""
    if avg_loss <= 0:
        return 0.25
    b = avg_win / avg_loss
    p = win_rate
    q = 1 - p
    f = (b * p - q) / b if b > 0 else 0
    return max(0, min(f, 0.5))  # cap at 50%


def risk_percent(capital: float, risk_pct: float, price: float,
                 stop_pct: float) -> int:
    """Position size based on risk per trade."""
    risk_amount = capital * risk_pct
    stop_distance = price * stop_pct
    if stop_distance <= 0:
        return 0
    shares = int(risk_amount / stop_distance / 100) * 100
    return max(shares, 0)
