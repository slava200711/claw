from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from src.core.config import PROD_TRADING_ENABLED
from src.data.sqlite_store import SQLiteStore
from src.trading.executor import ExecutionResult, execute_prod_order, execute_test_order
from src.trading.risk_manager import RiskManager
from src.trading.strategy import sma_signal

logger = logging.getLogger(__name__)
audit_logger = logging.getLogger("trade.audit")


def run_trader_once(
    db_path: Path,
    symbol: str,
    interval: str,
    mode: str,
    quantity: float,
    short_window: int = 5,
    long_window: int = 20,
    risk_manager: RiskManager | None = None,
) -> ExecutionResult | None:
    closes = _read_latest_closes(db_path=db_path, symbol=symbol, interval=interval, limit=long_window + 5)
    signal = sma_signal(closes=closes, short_window=short_window, long_window=long_window)

    logger.info("trader_signal", extra={"symbol": symbol, "interval": interval, "mode": mode, "action": signal.action, "reason": signal.reason})

    if signal.action == "HOLD":
        audit_logger.info("trade_skipped", extra={"mode": mode, "symbol": symbol, "reason": "hold_signal"})
        return None

    store = SQLiteStore(db_path)
    rm = risk_manager or RiskManager()
    decision = rm.pre_trade_check(store=store, mode=mode, quantity=quantity)
    if not decision.allowed:
        logger.warning("trade_blocked_by_risk", extra={"mode": mode, "symbol": symbol, "reason": decision.reason})
        audit_logger.warning("trade_blocked", extra={"mode": mode, "symbol": symbol, "quantity": quantity, "reason": decision.reason})
        return None

    price = closes[-1]

    if mode == "test":
        result = execute_test_order(store=store, symbol=symbol, side=signal.action, quantity=quantity, price=price)
        rm.post_trade_update(store=store, mode="test", pnl=result.pnl)
        return result

    if mode == "prod":
        if not PROD_TRADING_ENABLED:
            raise RuntimeError("PROD trading disabled. Set ENABLE_PROD_TRADING=1 explicitly.")
        result = execute_prod_order(store=store, symbol=symbol, side=signal.action, quantity=quantity, price_hint=price)
        rm.post_trade_update(store=store, mode="real", pnl=result.pnl)
        return result

    raise ValueError("mode must be 'test' or 'prod'")


def _read_latest_closes(db_path: Path, symbol: str, interval: str, limit: int) -> list[float]:
    con = sqlite3.connect(db_path)
    rows = con.execute(
        """
        SELECT close_price
        FROM klines
        WHERE symbol = ? AND interval = ?
        ORDER BY open_time DESC
        LIMIT ?
        """,
        (symbol, interval, limit),
    ).fetchall()
    con.close()
    closes = [float(r[0]) for r in rows]
    closes.reverse()
    return closes
