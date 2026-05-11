"""Performance metrics for backtest results."""
import math
import numpy as np
from typing import List, Dict


def calculate_metrics(equity_curve: List[float], trades: List[Dict],
                      initial_capital: float) -> Dict:
    """Compute comprehensive performance metrics."""
    if not equity_curve or len(equity_curve) < 2:
        return {"error": "insufficient data"}

    equity = np.array(equity_curve, dtype=float)
    returns = np.diff(equity) / equity[:-1]
    total_return = (equity[-1] - initial_capital) / initial_capital

    # Annualized return (assuming daily data, ~252 trading days)
    n_days = len(equity) - 1
    ann_return = (1 + total_return) ** (252 / max(n_days, 1)) - 1 if n_days > 0 else 0

    # Volatility
    daily_vol = np.std(returns, ddof=1) if len(returns) > 1 else 0
    ann_vol = daily_vol * math.sqrt(252)

    # Sharpe ratio (assuming 2% risk-free rate)
    rf_daily = 0.02 / 252
    excess = returns - rf_daily
    sharpe = (np.mean(excess) / max(np.std(returns, ddof=1), 1e-10)) * math.sqrt(252) if len(returns) > 0 else 0

    # Sortino ratio
    downside = returns[returns < 0]
    downside_std = np.std(downside, ddof=1) if len(downside) > 1 else 1e-10
    sortino = ((np.mean(returns) - rf_daily) / downside_std) * math.sqrt(252) if len(returns) > 0 else 0

    # Max drawdown
    peak = np.maximum.accumulate(equity)
    drawdown = (equity - peak) / peak
    max_dd = np.min(drawdown) if len(drawdown) > 0 else 0
    max_dd_pct = abs(max_dd) * 100

    # Calmar ratio
    calmar = ann_return / max(abs(max_dd), 1e-10) if max_dd != 0 else 0

    # Trade statistics
    total_trades = len(trades)
    winning = [t for t in trades if t.get("pnl", 0) > 0]
    losing = [t for t in trades if t.get("pnl", 0) < 0]
    win_rate = len(winning) / max(total_trades, 1)

    avg_win = np.mean([t["pnl"] for t in winning]) if winning else 0
    avg_loss = abs(np.mean([t["pnl"] for t in losing])) if losing else 0
    profit_factor = avg_win / max(avg_loss, 1e-10) if avg_loss > 0 else float("inf")

    # Win/loss by direction
    buy_hold_return = (equity[-1] - initial_capital) / initial_capital if initial_capital > 0 else 0

    return {
        "total_return_pct": round(total_return * 100, 2),
        "annualized_return_pct": round(ann_return * 100, 2),
        "annualized_vol_pct": round(ann_vol * 100, 2),
        "sharpe_ratio": round(sharpe, 3),
        "sortino_ratio": round(sortino, 3),
        "max_drawdown_pct": round(max_dd_pct, 2),
        "calmar_ratio": round(calmar, 3),
        "total_trades": total_trades,
        "win_rate": round(win_rate * 100, 2),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "profit_factor": round(profit_factor, 2) if profit_factor != float("inf") else "inf",
        "buy_hold_return_pct": round(buy_hold_return * 100, 2),
        "final_equity": round(equity[-1], 2),
    }
