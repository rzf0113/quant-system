"""Baostock data source - free A-stock data, no token required."""
import baostock as bs
from datetime import date, datetime, timedelta
from typing import Optional, List
from .base import DataSource, DataSourceError

FREQ_MAP = {"d": "d", "w": "w", "m": "m"}
ADJUST_MAP = {None: "3", "1": "1", "2": "2"}


def _bs_code(code: str) -> str:
    parts = code.split(".")
    if len(parts) == 2:
        return f"{parts[1].lower()}.{parts[0]}"
    return code


class BaostockSource(DataSource):
    """Baostock data source. Keeps persistent connection."""

    name = "baostock"
    _logged_in = False

    def _ensure_login(self):
        if not BaostockSource._logged_in:
            lg = bs.login()
            if lg.error_code != "0":
                raise DataSourceError(f"Baostock login failed: {lg.error_msg}")
            BaostockSource._logged_in = True

    def _find_trading_day(self):
        """Find a recent date that baostock actually has data for."""
        today = date.today()
        for offset in range(30):
            d = today - timedelta(days=offset)
            rs = bs.query_all_stock(day=d.strftime("%Y-%m-%d"))
            if rs.error_code == "0" and rs.next():
                # Re-query since we advanced the cursor with .next()
                return bs.query_all_stock(day=d.strftime("%Y-%m-%d"))
        return None

    def get_bars(self, code: str, start: date, end: date,
                 freq: str = "d", adjust: Optional[str] = None) -> List[dict]:
        self._ensure_login()
        bs_code = _bs_code(code)
        freq_s = FREQ_MAP.get(freq, "d")
        adj = ADJUST_MAP.get(adjust, "3")

        fields = "date,open,high,low,close,volume,amount"
        rs = bs.query_history_k_data_plus(
            bs_code, fields,
            start_date=start.strftime("%Y-%m-%d"),
            end_date=end.strftime("%Y-%m-%d"),
            frequency=freq_s, adjustflag=adj
        )
        if rs.error_code != "0":
            raise DataSourceError(f"Baostock query failed: {rs.error_msg}")

        rows = []
        while rs.next():
            d = rs.get_row_data()
            rows.append({
                "code": code,
                "date": d[0],
                "open": float(d[1]) if d[1] else 0,
                "high": float(d[2]) if d[2] else 0,
                "low": float(d[3]) if d[3] else 0,
                "close": float(d[4]) if d[4] else 0,
                "volume": float(d[5]) if d[5] else 0,
                "amount": float(d[6]) if d[6] else 0,
            })
        return rows

    def get_stock_list(self) -> List[dict]:
        self._ensure_login()
        rs = self._find_trading_day()
        if rs is None:
            raise DataSourceError("Baostock: no trading day found in last 30 days")
        if rs.error_code != "0":
            raise DataSourceError(f"Baostock stock list failed: {rs.error_msg}")

        stocks = []
        while rs.next():
            d = rs.get_row_data()
            raw_code = str(d[0])
            parts = raw_code.split(".")
            if len(parts) == 2:
                our_code = f"{parts[1]}.{parts[0].upper()}"
            else:
                our_code = raw_code

            stocks.append({
                "code": our_code,
                "name": str(d[2]),
                "market": parts[-1].upper() if len(parts) == 2 else "",
                "industry": "",
                "list_date": None,
                "status": "L" if str(d[1]) == "1" else "D",
            })
        return stocks

    def is_ready(self) -> bool:
        try:
            self._ensure_login()
            return True
        except:
            return False
