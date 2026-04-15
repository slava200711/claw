from __future__ import annotations

import os
from pathlib import Path


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _env_list(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "data.db")))
MEXC_BASE_URL = os.getenv("MEXC_BASE_URL", "https://api.mexc.com")
DEFAULT_SYMBOL = os.getenv("DEFAULT_SYMBOL", "BTCUSDT")
DEFAULT_INTERVAL = os.getenv("DEFAULT_INTERVAL", "1m")
DEFAULT_LOOP_SECONDS = _env_int("DEFAULT_LOOP_SECONDS", 30)
DEFAULT_DASHBOARD_PAIRS = _env_list("DEFAULT_DASHBOARD_PAIRS", ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT"])

RETENTION_DAYS = _env_int("RETENTION_DAYS", 30)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_JSON = os.getenv("LOG_JSON", "1") == "1"

HEALTH_HOST = os.getenv("HEALTH_HOST", "0.0.0.0")
HEALTH_PORT = _env_int("HEALTH_PORT", 8081)

MEXC_API_KEY = os.getenv("MEXC_API_KEY", "")
MEXC_API_SECRET = os.getenv("MEXC_API_SECRET", "")

PROD_TRADING_ENABLED = os.getenv("ENABLE_PROD_TRADING", "0") == "1"


RISK_DAILY_LOSS_LIMIT = float(os.getenv("RISK_DAILY_LOSS_LIMIT", "100"))
RISK_MAX_POSITION_SIZE = float(os.getenv("RISK_MAX_POSITION_SIZE", "0.01"))
RISK_LOSS_STREAK_LIMIT = _env_int("RISK_LOSS_STREAK_LIMIT", 3)
RISK_COOLDOWN_SECONDS = _env_int("RISK_COOLDOWN_SECONDS", 900)
RISK_EMERGENCY_STOP = os.getenv("RISK_EMERGENCY_STOP", "0") == "1"

TRADE_AUDIT_LOG = os.getenv("TRADE_AUDIT_LOG", str(BASE_DIR / "logs" / "trade_audit.log"))
