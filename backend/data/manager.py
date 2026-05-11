"""Data manager - coordinates data sources and local caching."""
from datetime import date, timedelta
from typing import Optional, List, Type
from sqlalchemy.orm import Session

from .base import DataSource
from .baostock_source import BaostockSource
from .tushare_source import TushareSource
from .generator import generate_sample_data
from ..database.repository import (
    upsert_stock, upsert_daily_price, get_prices,
    has_prices, get_all_stocks, search_stocks
)


class DataManager:
    """Central data coordinator. Handles caching and source switching."""

    def __init__(self):
        self._sources = {
            "baostock": BaostockSource(),
            "tushare": TushareSource(),
        }
        self._active_source: str = "baostock"

    @property
    def active_source(self) -> DataSource:
        return self._sources.get(self._active_source, self._sources["baostock"])

    def set_source(self, name: str):
        if name in self._sources:
            self._active_source = name

    def get_source_names(self) -> List[str]:
        return list(self._sources.keys())

    def get_source_status(self) -> dict:
        return {n: s.is_ready() for n, s in self._sources.items()}

    # ── Data Fetching ──────────────────────────────────────────

    def fetch_and_cache(self, db: Session, code: str,
                        start: Optional[date] = None,
                        end: Optional[date] = None,
                        adjust: Optional[str] = None,
                        source_name: Optional[str] = None) -> int:
        """Fetch data from source and store in local DB. Returns row count."""
        src = self._sources.get(source_name, self.active_source)
        if start is None:
            start = date(2020, 1, 1)
        if end is None:
            end = date.today()

        bars = src.get_bars(code, start, end, "d", adjust)
        count = 0
        for bar in bars:
            try:
                d = bar["date"]
                if isinstance(d, str) and "-" in d:
                    bar_date = date.fromisoformat(d)
                elif isinstance(d, str):
                    bar_date = date(int(d[:4]), int(d[4:6]), int(d[6:8]))
                else:
                    bar_date = d

                upsert_daily_price(
                    db, code, bar_date,
                    bar["open"], bar["high"], bar["low"],
                    bar["close"], bar.get("volume", 0),
                    bar.get("amount", 0), adjust
                )
                count += 1
            except Exception:
                continue
        return count

    def fetch_stock_list(self, db: Session, source_name: Optional[str] = None) -> int:
        """Fetch stock list from source and cache in DB."""
        src = self._sources.get(source_name, self.active_source)
        stocks = src.get_stock_list()
        count = 0
        for s in stocks:
            try:
                upsert_stock(db, s["code"], s["name"], s.get("market", ""),
                             s.get("industry", ""), s.get("list_date"),
                             s.get("status", "L"))
                count += 1
            except Exception:
                continue
        return count

    # ── Local Data Access ──────────────────────────────────────

    def get_stocks(self, db: Session, keyword: str = "") -> List[dict]:
        if keyword:
            stocks = search_stocks(db, keyword)
        else:
            stocks = get_all_stocks(db)
        return [{"code": s.code, "name": s.name, "market": s.market,
                 "industry": s.industry, "list_date": str(s.list_date) if s.list_date else "",
                 "status": s.status} for s in stocks]

    def get_price_data(self, db: Session, code: str,
                       start: date, end: date,
                       adjust: Optional[str] = None) -> List[dict]:
        prices = get_prices(db, code, start, end, adjust)
        return [{"code": p.code, "date": str(p.date),
                 "open": p.open, "high": p.high, "low": p.low,
                 "close": p.close, "volume": p.volume, "amount": p.amount}
                for p in prices]

    def has_data(self, db: Session, code: str, adjust: Optional[str] = None) -> bool:
        return has_prices(db, code, adjust)

    # ── Demo Data ──────────────────────────────────────────────

    def seed_demo_data(self, db: Session, num_stocks: int = 5) -> int:
        """Generate sample OHLCV data for testing."""
        return generate_sample_data(db, num_stocks)
