"""Sample OHLCV data generator for testing/demo purposes."""
import random
from datetime import date, timedelta
from typing import Optional, List
from sqlalchemy.orm import Session

from ..database.schema import Stock, DailyPrice


def _random_walk(start_price: float, days: int, volatility: float = 0.02) -> list:
    prices = [start_price]
    for _ in range(days):
        prices.append(prices[-1] * (1 + random.gauss(0, volatility)))
    return prices


def _generate_bars(prices: list, base_date: date, volume_base: float) -> list:
    bars = []
    for i in range(len(prices) - 1):
        close = prices[i + 1]
        prev = prices[i]
        high = max(prev, close) * (1 + abs(random.gauss(0, 0.005)))
        low = min(prev, close) * (1 - abs(random.gauss(0, 0.005)))
        if high < low:
            high, low = low, high
        vol = volume_base * random.uniform(0.5, 1.5)
        bars.append({
            "open": round(prev, 2), "high": round(high, 2),
            "low": round(low, 2), "close": round(close, 2),
            "volume": round(vol, 0),
            "amount": round(vol * (prev + close) / 2, 0),
            "date": base_date + timedelta(days=i),
        })
    return bars


SAMPLE_STOCKS = [
    ("000001.SZ", "平安银行", "SZ", "银行"),
    ("000002.SZ", "万科A", "SZ", "房地产"),
    ("600519.SH", "贵州茅台", "SH", "食品饮料"),
    ("000333.SZ", "美的集团", "SZ", "家用电器"),
    ("601318.SH", "中国平安", "SH", "保险"),
    ("300750.SZ", "宁德时代", "SZ", "电力设备"),
    ("000858.SZ", "五粮液", "SZ", "食品饮料"),
    ("600036.SH", "招商银行", "SH", "银行"),
    ("002415.SZ", "海康威视", "SZ", "计算机"),
    ("600276.SH", "恒瑞医药", "SH", "医药生物"),
]


def generate_sample_data(db: Session, num_stocks: int = 5,
                         start_year: int = 2020,
                         end_year: Optional[int] = None) -> int:
    """Populate database with sample stock prices. Uses bulk insert."""
    if end_year is None:
        end_year = date.today().year
    start_date = date(start_year, 1, 1)
    end_date = date(end_year, 12, 31)
    total_days = (end_date - start_date).days
    all_prices: List[DailyPrice] = []

    sample = SAMPLE_STOCKS[:num_stocks]
    for code, name, market, industry in sample:
        # Upsert stock
        existing = db.get(Stock, code)
        if existing:
            existing.name = name
        else:
            db.add(Stock(code=code, name=name, market=market,
                         industry=industry, list_date=start_date, status="L"))

        # Generate prices
        base_price = random.uniform(10, 200)
        prices = _random_walk(base_price, total_days)
        bars = _generate_bars(prices, start_date, base_price * 1_000_000)

        for bar in bars:
            all_prices.append(DailyPrice(
                code=code, date=bar["date"],
                open=bar["open"], high=bar["high"],
                low=bar["low"], close=bar["close"],
                volume=bar["volume"], amount=bar["amount"],
            ))

    db.commit()  # commit stocks

    # Bulk insert prices in chunks of 1000
    chunk_size = 1000
    for i in range(0, len(all_prices), chunk_size):
        chunk = all_prices[i:i + chunk_size]
        db.bulk_save_objects(chunk)
        db.commit()

    return len(all_prices)
