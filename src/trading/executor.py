from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from src.data.mexc_client import place_market_order
from src.data.sqlite_store import SQLiteStore

logger = logging.getLogger(__name__)
audit_logger = logging.getLogger("trade.audit")


@dataclass(slots=True)
class ExecutionResult:
    mode: str
    side: str
    symbol: str
    quantity: float
    price: float
    order_id: str
    pnl: float


def execute_test_order(store: SQLiteStore, symbol: str, side: str, quantity: float, price: float) -> ExecutionResult:
    base_asset, quote_asset = _split_symbol(symbol)

    base_bal = _get_balance(store, base_asset)
    quote_bal = _get_balance(store, quote_asset)

    pnl = 0.0
    if side == "BUY":
        cost = quantity * price
        if quote_bal < cost:
            logger.error("test_order_rejected_insufficient_quote", extra={"symbol": symbol, "side": side, "need": cost, "have": quote_bal})
            raise RuntimeError(f"Insufficient test {quote_asset} balance: have={quote_bal}, need={cost}")
        store.upsert_virtual_balance(quote_asset, quote_bal - cost, 0)
        store.upsert_virtual_balance(base_asset, base_bal + quantity, 0)
    else:
        if base_bal < quantity:
            logger.error("test_order_rejected_insufficient_base", extra={"symbol": symbol, "side": side, "need": quantity, "have": base_bal})
            raise RuntimeError(f"Insufficient test {base_asset} balance: have={base_bal}, need={quantity}")
        proceeds = quantity * price
        store.upsert_virtual_balance(base_asset, base_bal - quantity, 0)
        store.upsert_virtual_balance(quote_asset, quote_bal + proceeds, 0)

        last_buy = store.get_last_buy_price(mode="test", symbol=symbol)
        if last_buy is not None:
            pnl = (price - last_buy) * quantity

    now_ms = int(time.time() * 1000)
    store.record_trade(mode="test", symbol=symbol, side=side, quantity=quantity, price=price, trade_time=now_ms, pnl=pnl)

    result = ExecutionResult(mode="test", side=side, symbol=symbol, quantity=quantity, price=price, order_id=f"test-{now_ms}", pnl=pnl)
    audit_logger.info(
        "trade_executed",
        extra={
            "mode": result.mode,
            "symbol": result.symbol,
            "side": result.side,
            "quantity": result.quantity,
            "price": result.price,
            "order_id": result.order_id,
            "pnl": result.pnl,
        },
    )
    return result


def execute_prod_order(store: SQLiteStore, symbol: str, side: str, quantity: float, price_hint: float) -> ExecutionResult:
    logger.info("prod_order_submitting", extra={"symbol": symbol, "side": side, "quantity": quantity, "price_hint": price_hint})
    response = place_market_order(symbol=symbol, side=side, quantity=quantity)
    order_id = str(response.get("orderId", "unknown"))

    pnl = 0.0
    if side == "SELL":
        last_buy = store.get_last_buy_price(mode="real", symbol=symbol)
        if last_buy is not None:
            pnl = (price_hint - last_buy) * quantity

    now_ms = int(time.time() * 1000)
    store.record_trade(mode="real", symbol=symbol, side=side, quantity=quantity, price=price_hint, trade_time=now_ms, pnl=pnl)

    result = ExecutionResult(mode="prod", side=side, symbol=symbol, quantity=quantity, price=price_hint, order_id=order_id, pnl=pnl)
    audit_logger.info(
        "trade_executed",
        extra={
            "mode": result.mode,
            "symbol": result.symbol,
            "side": result.side,
            "quantity": result.quantity,
            "price": result.price,
            "order_id": result.order_id,
            "pnl": result.pnl,
            "exchange_response": response,
        },
    )
    return result


def _split_symbol(symbol: str) -> tuple[str, str]:
    if symbol.endswith("USDT"):
        return symbol[:-4], "USDT"
    raise ValueError(f"Unsupported symbol format for virtual portfolio: {symbol}")


def _get_balance(store: SQLiteStore, asset: str) -> float:
    with store.connect() as con:
        row = con.execute("SELECT free FROM virtual_balances WHERE asset = ?", (asset,)).fetchone()
    return float(row[0]) if row else 0.0
