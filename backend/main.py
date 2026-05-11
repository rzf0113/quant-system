"""FastAPI application for the quant investment system."""
import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel

from .config import API_HOST, API_PORT
from .database import init_db, get_db
from .data.manager import DataManager
from .backtest.engine import run_backtest, run_optimization
from .strategies.base import list_strategies, get_strategy_info
from .indicators.base import list_indicators, get_indicator


app = FastAPI(title="量化投资系统 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

data_mgr = DataManager()


# ── Lifecycle ───────────────────────────────────────────────────

@app.on_event("startup")
def startup():
    init_db()


# ── Request/Response Models ─────────────────────────────────────

class BacktestRequest(BaseModel):
    strategy_name: str
    params: dict = {}
    codes: List[str]
    start_date: str
    end_date: str
    initial_capital: float = 1_000_000.0

class OptimizeRequest(BaseModel):
    strategy_name: str
    base_params: dict = {}
    param_grid: dict
    codes: List[str]
    start_date: str
    end_date: str
    initial_capital: float = 1_000_000.0

class DataSourceConfig(BaseModel):
    source: str
    tushare_token: str = ""

class FetchDataRequest(BaseModel):
    codes: List[str]
    start_date: str
    end_date: str
    adjust: Optional[str] = None


# ── Health ──────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "time": datetime.now().isoformat()}


# ── Data Sources ────────────────────────────────────────────────

@app.get("/api/sources")
def get_sources():
    return {
        "sources": data_mgr.get_source_names(),
        "active": data_mgr._active_source,
        "status": data_mgr.get_source_status(),
    }

@app.post("/api/sources/switch")
def switch_source(cfg: DataSourceConfig):
    from .data.tushare_source import TUSHARE_TOKEN
    import os as _os
    if cfg.source == "tushare" and cfg.tushare_token:
        _os.environ["TUSHARE_TOKEN"] = cfg.tushare_token
        import importlib
        importlib.reload(__import__("backend.data.tushare_source", fromlist=[""]))
        from .data.tushare_source import TushareSource
        # Reset singleton
        TushareSource._api = None
    data_mgr.set_source(cfg.source)
    return {"active": data_mgr._active_source}


# ── Stocks ──────────────────────────────────────────────────────

@app.get("/api/stocks")
def get_stocks(keyword: str = ""):
    for db in get_db():
        return data_mgr.get_stocks(db, keyword)

@app.post("/api/stocks/fetch")
def fetch_stocks():
    for db in get_db():
        count = data_mgr.fetch_stock_list(db)
        return {"fetched": count}


# ── Price Data ──────────────────────────────────────────────────

@app.get("/api/bars/{code}")
def get_bars(code: str, start: str = "2020-01-01",
             end: Optional[str] = None, adjust: Optional[str] = None):
    end_date = date.fromisoformat(end) if end else date.today()
    start_date = date.fromisoformat(start)
    for db in get_db():
        return {"code": code, "bars": data_mgr.get_price_data(
            db, code, start_date, end_date, adjust)}

@app.post("/api/bars/fetch")
def fetch_bars(req: FetchDataRequest):
    total = 0
    for db in get_db():
        for code in req.codes:
            start = date.fromisoformat(req.start_date) if req.start_date else date(2020, 1, 1)
            end = date.fromisoformat(req.end_date) if req.end_date else date.today()
            total += data_mgr.fetch_and_cache(db, code, start, end, req.adjust)
        return {"fetched": total}

@app.post("/api/bars/seed")
def seed_demo(num_stocks: int = 5):
    for db in get_db():
        count = data_mgr.seed_demo_data(db, num_stocks)
        return {"generated": count}


# ── Indicators ─────────────────────────────────────────────────

@app.get("/api/indicators")
def get_indicators():
    return {"indicators": list_indicators()}

@app.api_route("/api/indicators/calculate", methods=["GET", "POST"])
def calculate_indicator(name: str, code: str, params: Optional[str] = None):
    from .database.repository import get_prices
    import json as _json
    p = _json.loads(params) if params else {}
    for db in get_db():
        prices = get_prices(db, code, date(2020, 1, 1), date.today())
        if not prices:
            raise HTTPException(404, "No data available")
        bars = [{"close": p.close, "high": p.high, "low": p.low,
                 "volume": p.volume, "date": str(p.date)} for p in prices]
        ind = get_indicator(name)
        result = ind.calculate(bars, **p)
        return {"code": code, "indicator": name, "bars": result}


# ── Strategies ─────────────────────────────────────────────────

@app.get("/api/strategies")
def get_strategies():
    return {"strategies": [
        {"name": n, **get_strategy_info(n)} for n in list_strategies()
    ]}

@app.get("/api/strategies/{name}/source")
def get_strategy_source(name: str):
    """Return the Python source code of a strategy."""
    from .strategies.base import _STRATEGY_REGISTRY
    import inspect, os
    cls = _STRATEGY_REGISTRY.get(name)
    if not cls:
        raise HTTPException(404, "Strategy not found")
    try:
        source = inspect.getsource(cls)
        return {"name": name, "source": source}
    except Exception as e:
        raise HTTPException(500, f"Cannot read source: {e}")

class SaveStrategyData(BaseModel):
    name: str
    description: str = ""
    source: str
    params_spec: list = []

@app.post("/api/strategies/save")
def save_strategy(data: SaveStrategyData):
    """Save a new strategy and register it."""
    import os, importlib, sys
    from .strategies.base import _STRATEGY_REGISTRY

    strategies_dir = os.path.join(os.path.dirname(__file__), "strategies")
    safe_name = "".join(c for c in data.name if c.isalnum() or c == "_")
    if not safe_name:
        raise HTTPException(400, "Invalid strategy name")
    filename = os.path.join(strategies_dir, f"user_{safe_name}.py")

    if os.path.exists(filename):
        raise HTTPException(409, f"Strategy '{data.name}' already exists")

    # Wrap source in a proper strategy module
    code = f'''"""User-defined strategy: {data.name}"""
from typing import List, Dict, Optional
from .base import Strategy, register_strategy

@register_strategy
class {safe_name}(Strategy):
    name = "{safe_name}"
    description = "{data.description}"
    params_spec = {data.params_spec}

{data.source}
'''
    with open(filename, "w", encoding="utf-8") as f:
        f.write(code)

    # Dynamically import to register
    spec = importlib.util.spec_from_file_location(f"backend.strategies.user_{safe_name}", filename)
    if spec and spec.loader:
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)

    return {"name": safe_name, "file": filename}


# ── Backtest ────────────────────────────────────────────────────

@app.post("/api/backtest/debug")
def backtest_debug(req: BacktestRequest):
    from .backtest.engine import run_backtest_debug as _debug
    for db in get_db():
        result = _debug(
            db, data_mgr,
            req.strategy_name, req.params, req.codes,
            date.fromisoformat(req.start_date),
            date.fromisoformat(req.end_date),
            req.initial_capital,
        )
        return result

@app.post("/api/backtest/run")
def backtest(req: BacktestRequest):
    for db in get_db():
        result = run_backtest(
            db, data_mgr,
            req.strategy_name, req.params, req.codes,
            date.fromisoformat(req.start_date),
            date.fromisoformat(req.end_date),
            req.initial_capital,
        )
        return result

@app.post("/api/backtest/optimize")
def optimize(req: OptimizeRequest):
    for db in get_db():
        results = run_optimization(
            db, data_mgr,
            req.strategy_name, req.base_params, req.param_grid,
            req.codes,
            date.fromisoformat(req.start_date),
            date.fromisoformat(req.end_date),
            req.initial_capital,
        )
        return {"results": results[:20]}  # top 20

@app.post("/api/backtest/runs/batch-delete")
def batch_delete_runs(data: dict):
    ids = data.get("ids", [])
    from .database.repository import delete_run as _delete
    deleted = 0
    for db in get_db():
        for rid in ids:
            if _delete(db, rid):
                deleted += 1
        return {"deleted": deleted}

@app.get("/api/backtest/runs")
def get_runs():
    from .database.repository import get_runs
    for db in get_db():
        runs = get_runs(db)
        return {"runs": [{
            "id": r.id, "strategy_name": r.strategy_name,
            "params": r.params, "codes": r.codes,
            "start_date": str(r.start_date), "end_date": str(r.end_date),
            "initial_capital": r.initial_capital,
            "metrics": r.metrics, "trades_count": r.trades_count,
            "status": r.status, "created_at": str(r.created_at),
        } for r in runs]}

@app.delete("/api/backtest/runs/{run_id}")
def delete_run(run_id: int):
    from .database.repository import delete_run as _delete
    for db in get_db():
        ok = _delete(db, run_id)
        return {"deleted": ok}

@app.get("/api/backtest/runs/{run_id}/trades")
def get_run_trades(run_id: int):
    from .database.repository import get_trades
    for db in get_db():
        trades = get_trades(db, run_id)
        return {"trades": [{
            "id": t.id, "code": t.code, "date": str(t.date),
            "direction": t.direction, "price": t.price,
            "shares": t.shares, "commission": t.commission,
            "pnl": t.pnl, "pnl_pct": t.pnl_pct,
        } for t in trades]}


# ── Evaluation ─────────────────────────────────────────────────

@app.get("/api/backtest/runs/{run_id}/eval")
def get_eval(run_id: int):
    from .database.repository import get_eval as _get_eval
    for db in get_db():
        e = _get_eval(db, run_id)
        if not e:
            return {"run_id": run_id, "rating": 0, "notes": "", "tags": ""}
        return {"run_id": e.run_id, "rating": e.rating,
                "notes": e.notes, "tags": e.tags}

class EvalData(BaseModel):
    rating: int = 0
    notes: str = ""
    tags: str = ""

@app.post("/api/backtest/runs/{run_id}/eval")
def save_eval(run_id: int, data: EvalData):
    from .database.repository import save_eval as _save_eval
    for db in get_db():
        e = _save_eval(db, run_id, data.rating, data.notes, data.tags)
        return {"run_id": e.run_id, "rating": e.rating,
                "notes": e.notes, "tags": e.tags}


# ── Entry Point ─────────────────────────────────────────────────

def start():
    uvicorn.run("backend.main:app", host=API_HOST, port=API_PORT, reload=True)

if __name__ == "__main__":
    start()
