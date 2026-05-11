"""Data access layer for the quant system."""
from datetime import date, datetime
from typing import Optional, List
from sqlalchemy.orm import Session
from .schema import Stock, DailyPrice, BacktestRun, Trade, BacktestEval


# ── Stocks ──────────────────────────────────────────────────────

def upsert_stock(db: Session, code: str, name: str, market: str = "",
                 industry: str = "", list_date: Optional[date] = None,
                 status: str = "L") -> Stock:
    stock = db.get(Stock, code)
    if stock:
        stock.name = name
        stock.status = status
        if industry: stock.industry = industry
    else:
        stock = Stock(code=code, name=name, market=market,
                      industry=industry, list_date=list_date,
                      status=status, created_at=datetime.now())
        db.add(stock)
    db.commit()
    return stock


def get_all_stocks(db: Session) -> List[Stock]:
    return db.query(Stock).filter(Stock.status == "L").order_by(Stock.code).all()


def search_stocks(db: Session, keyword: str) -> List[Stock]:
    pattern = f"%{keyword}%"
    return db.query(Stock).filter(
        Stock.status == "L",
        (Stock.code.like(pattern) | Stock.name.like(pattern))
    ).limit(50).all()


# ── Daily Prices ────────────────────────────────────────────────

def upsert_daily_price(db: Session, code: str, d: date,
                       open_p: float, high: float, low: float, close: float,
                       volume: float = 0, amount: float = 0,
                       adjust: str = None) -> DailyPrice:
    row = db.query(DailyPrice).filter(
        DailyPrice.code == code, DailyPrice.date == d,
        DailyPrice.adjust_flag == adjust
    ).first()
    if row:
        row.open = open_p; row.high = high; row.low = low
        row.close = close; row.volume = volume; row.amount = amount
    else:
        row = DailyPrice(code=code, date=d, open=open_p, high=high,
                         low=low, close=close, volume=volume,
                         amount=amount, adjust_flag=adjust)
        db.add(row)
    db.commit()
    return row


def get_prices(db: Session, code: str, start: date, end: date,
               adjust: str = None) -> List[DailyPrice]:
    q = db.query(DailyPrice).filter(
        DailyPrice.code == code,
        DailyPrice.date.between(start, end),
        DailyPrice.adjust_flag == adjust
    ).order_by(DailyPrice.date)
    return q.all()


def has_prices(db: Session, code: str, adjust: str = None) -> bool:
    return db.query(DailyPrice).filter(
        DailyPrice.code == code, DailyPrice.adjust_flag == adjust
    ).first() is not None


def count_prices(db: Session) -> int:
    return db.query(DailyPrice).count()


# ── Backtest Runs ───────────────────────────────────────────────

def create_run(db: Session, strategy_name: str, params: dict,
               codes: str, start_date: date, end_date: date,
               capital: float = 1_000_000.0) -> BacktestRun:
    run = BacktestRun(
        strategy_name=strategy_name, params=params, codes=codes,
        start_date=start_date, end_date=end_date,
        initial_capital=capital, status="pending",
        created_at=datetime.now()
    )
    db.add(run); db.commit(); db.refresh(run)
    return run


def update_run_metrics(db: Session, run_id: int, metrics: dict,
                       trades_count: int, status: str = "done"):
    run = db.query(BacktestRun).filter(BacktestRun.id == run_id).first()
    if run:
        run.metrics = metrics
        run.trades_count = trades_count
        run.status = status
        run.finished_at = datetime.now()
        db.commit()


def get_runs(db: Session, limit: int = 20) -> List[BacktestRun]:
    return db.query(BacktestRun).order_by(
        BacktestRun.created_at.desc()
    ).limit(limit).all()


def delete_run(db: Session, run_id: int) -> bool:
    """Delete a backtest run and all its associated data."""
    run = db.query(BacktestRun).filter(BacktestRun.id == run_id).first()
    if not run:
        return False
    # Delete associated trades, eval, and the run itself
    db.query(Trade).filter(Trade.run_id == run_id).delete()
    db.query(BacktestEval).filter(BacktestEval.run_id == run_id).delete()
    db.delete(run)
    db.commit()
    return True


# ── Trades ──────────────────────────────────────────────────────

def _parse_date(v):
    if isinstance(v, date):
        return v
    if isinstance(v, str):
        if "T" in v: v = v.split("T")[0]
        parts = v.split("-")
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    return v

def save_trades(db: Session, run_id: int, trades: List[dict]):
    for t in trades:
        row = Trade(
            run_id=run_id, code=t["code"], date=_parse_date(t["date"]),
            direction=t["direction"], price=t["price"],
            shares=t["shares"], commission=t.get("commission", 0),
            pnl=t.get("pnl", 0), pnl_pct=t.get("pnl_pct", 0)
        )
        db.add(row)
    db.commit()


def get_trades(db: Session, run_id: int) -> List[Trade]:
    return db.query(Trade).filter(Trade.run_id == run_id).order_by(Trade.date).all()


# ── Evaluation ──────────────────────────────────────────────────

from .schema import BacktestEval

def get_eval(db: Session, run_id: int) -> Optional[BacktestEval]:
    return db.query(BacktestEval).filter(BacktestEval.run_id == run_id).first()


def save_eval(db: Session, run_id: int, rating: int = 0,
              notes: str = "", tags: str = "") -> BacktestEval:
    row = get_eval(db, run_id)
    now = datetime.now()
    if row:
        row.rating = rating
        row.notes = notes
        row.tags = tags
        row.updated_at = now
    else:
        row = BacktestEval(run_id=run_id, rating=rating, notes=notes,
                           tags=tags, created_at=now, updated_at=now)
        db.add(row)
    db.commit()
    return row
