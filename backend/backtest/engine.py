"""Event-driven backtesting engine."""
from datetime import date, datetime
from typing import List, Dict, Optional, Callable
from sqlalchemy.orm import Session
import numpy as np

from ..database.repository import (
    create_run, update_run_metrics, save_trades, get_prices
)
from ..strategies.base import Strategy, get_strategy
from .metrics import calculate_metrics
from ..data.manager import DataManager


COMMISSION_RATE = 0.0003  # 0.03%
SLIPPAGE = 0.001          # 0.1%


def run_backtest(
    db: Session,
    data_mgr: DataManager,
    strategy_name: str,
    params: Dict,
    codes: List[str],
    start_date: date,
    end_date: date,
    initial_capital: float = 1_000_000.0,
    progress_callback: Optional[Callable] = None,
) -> Dict:
    """Run a complete backtest and return results.

    Returns dict with run_id, metrics, equity_curve, trades.
    """
    run = create_run(
        db, strategy_name, params, ",".join(codes),
        start_date, end_date, initial_capital
    )
    run_id = run.id

    try:
        strategy = get_strategy(strategy_name, params)
        assert strategy is not None, f"Strategy '{strategy_name}' not found"

        # Load price data for all codes
        bars_cache: Dict[str, List[Dict]] = {}
        all_dates: set = set()
        for code in codes:
            prices = data_mgr.get_price_data(db, code, start_date, end_date)
            if not prices:
                # Try from data source
                data_mgr.fetch_and_cache(db, code, start_date, end_date)
                prices = data_mgr.get_price_data(db, code, start_date, end_date)
            if prices:
                bars_cache[code] = prices
                for p in prices:
                    all_dates.add(p["date"])

        if not bars_cache or not all_dates:
            update_run_metrics(db, run_id, {"error": "no data"}, 0, "error")
            return {"run_id": run_id, "error": "no price data available"}

        # Sort all trading dates
        sorted_dates = sorted(all_dates)

        # Setup strategy
        strategy.setup(initial_capital, bars_cache)

        # Track per-bar date -> equity
        equity_curve = [initial_capital]
        all_trades = []
        current_bar_cache: Dict[str, int] = {code: 0 for code in codes}

        total_dates = len(sorted_dates)

        for bar_idx, bar_date in enumerate(sorted_dates):
            if progress_callback and bar_idx % 20 == 0:
                progress_callback(run_id, bar_idx / total_dates)

            # Update bar index for each stock
            for code in codes:
                prices = bars_cache.get(code, [])
                while (current_bar_cache[code] < len(prices) and
                       prices[current_bar_cache[code]]["date"] <= bar_date):
                    current_bar_cache[code] += 1

                bar_idx_cur = current_bar_cache[code] - 1
                if bar_idx_cur < 0:
                    continue

                current_bar = prices[bar_idx_cur]
                if current_bar["date"] != bar_date:
                    continue

                # Bars up to and including current
                bars_up_to = prices[:bar_idx_cur + 1]

                # Generate signal
                signal = strategy.on_bar(code, current_bar, bars_up_to)

                if signal:
                    price = signal["price"]
                    shares = signal["shares"]

                    if signal["action"] == "buy":
                        commission = price * shares * COMMISSION_RATE
                        cost = price * shares + commission
                        if cost <= strategy.cash:
                            strategy.cash -= cost
                            strategy.position += shares
                            trade = {
                                "code": code, "date": bar_date,
                                "direction": "buy", "price": price,
                                "shares": shares, "commission": commission,
                                "pnl": 0, "pnl_pct": 0,
                            }
                            all_trades.append(trade)
                            strategy.on_trade(trade)

                    elif signal["action"] == "sell" and strategy.position > 0:
                        shares = min(shares, strategy.position)
                        commission = price * shares * COMMISSION_RATE
                        proceeds = price * shares - commission
                        pnl = proceeds - (price * shares)  # rough pnl
                        if all_trades:
                            buy_price = all_trades[-1]["price"]
                            pnl = (price - buy_price) * shares - commission
                            pnl_pct = (price / buy_price - 1) * 100
                        else:
                            pnl = 0
                            pnl_pct = 0

                        strategy.cash += proceeds
                        strategy.position -= shares

                        trade = {
                            "code": code, "date": bar_date,
                            "direction": "sell", "price": price,
                            "shares": shares, "commission": commission,
                            "pnl": round(pnl, 2),
                            "pnl_pct": round(pnl_pct, 2),
                        }
                        all_trades.append(trade)
                        strategy.on_trade(trade)

            # Equity for this bar
            position_value = 0
            for code in codes:
                prices = bars_cache.get(code, [])
                idx = current_bar_cache.get(code, 0) - 1
                if 0 <= idx < len(prices):
                    if strategy.position > 0:
                        position_value = strategy.position * prices[idx]["close"]
            equity_curve.append(strategy.cash + position_value)

        # Calculate metrics
        metrics = calculate_metrics(equity_curve, all_trades, initial_capital)

        # Save results
        save_trades(db, run_id, all_trades)
        update_run_metrics(db, run_id, metrics, len(all_trades), "done")

        return {
            "run_id": run_id,
            "metrics": metrics,
            "equity_curve": [round(e, 2) for e in equity_curve],
            "dates": sorted_dates,
            "trades": all_trades,
            "strategy": strategy_name,
            "params": params,
        }

    except Exception as e:
        update_run_metrics(db, run_id, {"error": str(e)}, 0, "error")
        return {"run_id": run_id, "error": str(e)}


def run_backtest_debug(
    db: Session,
    data_mgr: DataManager,
    strategy_name: str,
    params: Dict,
    codes: List[str],
    start_date: date,
    end_date: date,
    initial_capital: float = 1_000_000.0,
) -> Dict:
    """Run backtest with detailed per-bar debug logging."""
    from ..indicators.base import get_indicator

    strategy = get_strategy(strategy_name, params)

    # Load data
    bars_cache = {}
    all_dates = set()
    for code in codes:
        prices = data_mgr.get_price_data(db, code, start_date, end_date)
        if not prices:
            data_mgr.fetch_and_cache(db, code, start_date, end_date)
            prices = data_mgr.get_price_data(db, code, start_date, end_date)
        if prices:
            bars_cache[code] = prices
            for p in prices:
                all_dates.add(p["date"])

    if not bars_cache or not all_dates:
        return {"error": "no price data"}

    sorted_dates = sorted(all_dates)
    strategy.setup(initial_capital, bars_cache)

    logs = []
    equity_curve = [initial_capital]
    all_trades = []
    current_idx = {code: 0 for code in codes}
    max_logs = 500  # limit debug output

    for bar_date in sorted_dates:
        for code in codes:
            prices = bars_cache.get(code, [])
            while current_idx[code] < len(prices) and prices[current_idx[code]]["date"] <= bar_date:
                current_idx[code] += 1

            idx = current_idx[code] - 1
            if idx < 0:
                continue
            bar = prices[idx]
            if bar["date"] != bar_date:
                continue

            bars_up_to = prices[:idx + 1]
            signal = strategy.on_bar(code, bar, bars_up_to)

            # Build debug entry
            entry = {"date": str(bar_date), "code": code, "close": bar["close"],
                     "position": strategy.position, "signal": None}

            # Capture common indicators from the last bar
            for key in ["sma_5", "sma_20", "sma_60", "ema_20", "macd_diff", "macd_dea", "macd_hist",
                         "rsi_14", "boll_mid", "boll_up", "boll_low", "kdj_k", "kdj_d", "kdj_j"]:
                if key in bar:
                    entry[key] = bar[key]

            if signal and len(logs) < max_logs:
                entry["signal"] = f"{signal['action']} @ {signal['price']} x {signal['shares']}"
                entry["action"] = signal["action"]
                entry["trade_price"] = signal["price"]
                entry["trade_shares"] = signal["shares"]

                # Execute trade (simplified)
                if signal["action"] == "buy":
                    cost = signal["price"] * signal["shares"] * (1 + COMMISSION_RATE)
                    if cost <= strategy.cash:
                        strategy.cash -= cost
                        strategy.position += signal["shares"]
                        all_trades.append(signal)
                elif signal["action"] == "sell" and strategy.position > 0:
                    shares = min(signal["shares"], strategy.position)
                    proceeds = signal["price"] * shares * (1 - COMMISSION_RATE)
                    strategy.cash += proceeds
                    strategy.position -= shares
                    all_trades.append(signal)

            if len(logs) < max_logs:
                logs.append(entry)

        # Equity
        pv = 0
        for code in codes:
            p = bars_cache.get(code, [])
            i = current_idx.get(code, 0) - 1
            if 0 <= i < len(p) and strategy.position > 0:
                pv = strategy.position * p[i]["close"]
        equity_curve.append(strategy.cash + pv)

    return {
        "strategy": strategy_name,
        "params": params,
        "codes": codes,
        "logs": logs[:max_logs],
        "total_bars": len(sorted_dates),
        "trades_count": len(all_trades),
        "final_equity": round(equity_curve[-1], 2),
        "total_return_pct": round((equity_curve[-1] / initial_capital - 1) * 100, 2),
    }


def run_optimization(
    db: Session,
    data_mgr: DataManager,
    strategy_name: str,
    base_params: Dict,
    param_grid: Dict[str, List],
    codes: List[str],
    start_date: date,
    end_date: date,
    initial_capital: float = 1_000_000.0,
) -> List[Dict]:
    """Grid search parameter optimization."""
    import itertools

    keys = list(param_grid.keys())
    values = list(param_grid.values())
    results = []

    for combo in itertools.product(*values):
        params = {**base_params}
        for k, v in zip(keys, combo):
            params[k] = v

        result = run_backtest(
            db, data_mgr, strategy_name, params,
            codes, start_date, end_date, initial_capital
        )

        if "metrics" in result and "error" not in result.get("metrics", {}):
            results.append({
                "params": params,
                "metrics": result["metrics"],
            })

    # Sort by Sharpe ratio descending
    results.sort(key=lambda r: r["metrics"].get("sharpe_ratio", -999), reverse=True)
    return results
