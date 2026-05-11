"""Abstract base class for stock data sources."""
from abc import ABC, abstractmethod
from datetime import date
from typing import List, Optional, Tuple


class DataSource(ABC):
    """Unified interface for all data sources."""

    name: str = "base"

    @abstractmethod
    def get_bars(self, code: str, start: date, end: date,
                 freq: str = "d", adjust: Optional[str] = None) -> List[dict]:
        """
        Fetch OHLCV data.

        Args:
            code: Stock code, e.g. "000001.SZ"
            start: Start date
            end: End date
            freq: "d" (daily), "w" (weekly), "m" (monthly)
            adjust: None (no adjust), "1" (forward), "2" (backward)

        Returns:
            List of dicts with keys:
                code, date, open, high, low, close, volume, amount
        """
        ...

    @abstractmethod
    def get_stock_list(self) -> List[dict]:
        """
        Fetch all available stocks.

        Returns:
            List of dicts with keys: code, name, market, industry, list_date, status
        """
        ...

    @abstractmethod
    def is_ready(self) -> bool:
        """Check if data source is ready for queries."""
        ...


class DataSourceError(Exception):
    """Raised when a data source operation fails."""
    pass
