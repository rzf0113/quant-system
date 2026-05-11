"""Tushare data source - comprehensive A-stock data (requires token)."""
import pandas as pd
from datetime import date, datetime
from typing import Optional, List
from .base import DataSource, DataSourceError
from ..config import TUSHARE_TOKEN


FREQ_MAP = {"d": "D", "w": "W", "m": "M"}
ADJUST_MAP = {None: "", "1": "qfq", "2": "hfq"}

# Some tushare calls may fail on Windows; we handle gracefully
_TUSHARE_AVAILABLE = False


def _check_tushare():
    """Lazy import tushare to avoid errors when not installed."""
    global _TUSHARE_AVAILABLE
    try:
        import tushare as ts
        if TUSHARE_TOKEN:
            ts.set_token(TUSHARE_TOKEN)
        _TUSHARE_AVAILABLE = True
        return ts
    except ImportError:
        _TUSHARE_AVAILABLE = False
        return None


def _mkt_suffix(code: str) -> str:
    """Normalize code: '000001' -> '000001.SZ'"""
    code = code.strip().upper()
    if "." in code:
        return code
    # Guess market: 6xxxxx -> SH, 0/3xxxxx -> SZ, 4/8xxxxx -> BJ
    if code.startswith("6"):
        return f"{code}.SH"
    elif code.startswith(("0", "3")):
        return f"{code}.SZ"
    elif code.startswith(("4", "8")):
        return f"{code}.BJ"
    return code


class TushareSource(DataSource):
    """Tushare Pro data source. Requires a valid token."""

    name = "tushare"
    _api = None

    @property
    def api(self):
        if TushareSource._api is None:
            ts = _check_tushare()
            if ts is None:
                raise DataSourceError("tushare package not installed")
            TushareSource._api = ts.pro_api() if TUSHARE_TOKEN else None
        if TushareSource._api is None:
            raise DataSourceError("Tushare token not configured")
        return TushareSource._api

    def get_bars(self, code: str, start: date, end: date,
                 freq: str = "d", adjust: Optional[str] = None) -> List[dict]:
        api = self.api
        ts_code = _mkt_suffix(code)
        adj = ADJUST_MAP.get(adjust, "")

        try:
            if freq == "d":
                df = api.daily(ts_code=ts_code,
                               start_date=start.strftime("%Y%m%d"),
                               end_date=end.strftime("%Y%m%d"),
                               adj=adj)
            elif freq == "w":
                df = api.weekly(ts_code=ts_code,
                                start_date=start.strftime("%Y%m%d"),
                                end_date=end.strftime("%Y%m%d"),
                                adj=adj)
            elif freq == "m":
                df = api.monthly(ts_code=ts_code,
                                 start_date=start.strftime("%Y%m%d"),
                                 end_date=end.strftime("%Y%m%d"),
                                 adj=adj)
            else:
                # minute data
                df = api.daily(ts_code=ts_code,
                               start_date=start.strftime("%Y%m%d"),
                               end_date=end.strftime("%Y%m%d"),
                               adj=adj)

            if df is None or df.empty:
                return []

            rows = []
            for _, r in df.iterrows():
                rows.append({
                    "code": ts_code,
                    "date": str(r["trade_date"]),
                    "open": float(r["open"]),
                    "high": float(r["high"]),
                    "low": float(r["low"]),
                    "close": float(r["close"]),
                    "volume": float(r.get("vol", 0)),
                    "amount": float(r.get("amount", 0)),
                })
            return rows
        except Exception as e:
            raise DataSourceError(f"Tushare query failed: {e}")

    def get_stock_list(self) -> List[dict]:
        api = self.api
        try:
            df = api.stock_basic(exchange="", list_status="L",
                                 fields="ts_code,symbol,name,area,industry,list_date,market,exchange")
            if df is None or df.empty:
                return []

            stocks = []
            for _, r in df.iterrows():
                list_date = None
                if r.get("list_date") and str(r["list_date"]) != "null":
                    try:
                        list_date = datetime.strptime(str(r["list_date"]), "%Y%m%d").date()
                    except: pass

                stocks.append({
                    "code": r.get("ts_code", ""),
                    "name": r.get("name", ""),
                    "market": r.get("market", ""),
                    "industry": r.get("industry", ""),
                    "list_date": list_date,
                    "status": "L",
                })
            return stocks
        except Exception as e:
            raise DataSourceError(f"Tushare stock list failed: {e}")

    def is_ready(self) -> bool:
        try:
            return self.api is not None
        except:
            return False
