"""Database models for the quant system."""
from sqlalchemy import Column, String, Float, Integer, DateTime, Text, Date, BigInteger, JSON
from .connection import Base


class Stock(Base):
    __tablename__ = "stocks"

    code = Column(String(16), primary_key=True)          # e.g. "000001.SZ"
    name = Column(String(64), nullable=False)             # "平安银行"
    market = Column(String(8), default="")                # "SZ" / "SH" / "BJ"
    industry = Column(String(64), default="")
    list_date = Column(Date, nullable=True)
    status = Column(String(8), default="L")               # L=上市, D=退市
    created_at = Column(DateTime, nullable=True)


class DailyPrice(Base):
    __tablename__ = "daily_prices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(16), index=True, nullable=False)
    date = Column(Date, index=True, nullable=False)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)          # shares
    amount = Column(Float)          # turnover
    adjust_flag = Column(String(4)) # 1=前复权, 2=后复权, None=不复权

    __table_args__ = ({"sqlite_autoincrement": True},)


class BacktestRun(Base):
    __tablename__ = "backtest_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    strategy_name = Column(String(64), nullable=False)
    params = Column(JSON)
    codes = Column(Text)
    start_date = Column(Date)
    end_date = Column(Date)
    initial_capital = Column(Float, default=1000000.0)
    metrics = Column(JSON)
    trades_count = Column(Integer, default=0)
    status = Column(String(16), default="pending")
    created_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)


class BacktestEval(Base):
    __tablename__ = "backtest_evals"

    run_id = Column(Integer, primary_key=True, nullable=False)
    rating = Column(Integer, default=0)                  # 1-5 stars
    notes = Column(Text, default="")
    tags = Column(Text, default="")                      # comma-separated
    created_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, index=True, nullable=False)
    code = Column(String(16), nullable=False)
    date = Column(Date, nullable=False)
    direction = Column(String(4))                         # buy / sell
    price = Column(Float)
    shares = Column(Float)
    commission = Column(Float, default=0.0)
    pnl = Column(Float, default=0.0)
    pnl_pct = Column(Float, default=0.0)
