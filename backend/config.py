"""Application configuration."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "quant.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)

# ── Tushare ────────────────────────────────────────────────────
# Set your Tushare token here or via env var TUSHARE_TOKEN
TUSHARE_TOKEN = os.getenv("TUSHARE_TOKEN", "")

# ── Baostock ───────────────────────────────────────────────────
# Baostock is free and doesn't need credentials

# ── API ─────────────────────────────────────────────────────────
API_HOST = "127.0.0.1"
API_PORT = 8765
