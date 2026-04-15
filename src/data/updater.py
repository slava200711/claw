from __future__ import annotations

import logging
import threading
from typing import Callable

from src.core.config import RETENTION_DAYS
from src.data.mexc_client import fetch_klines
from src.data.models import Kline
from src.data.sqlite_store import SQLiteStore

logger = logging.getLogger(__name__)


def update_once(
    store: SQLiteStore,
    symbol: str,
    interval: str,
    limit: int = 200,
    fetcher: Callable[..., list[Kline]] = fetch_klines,
) -> int:
    last_open_time = store.get_last_open_time(symbol=symbol, interval=interval)
    start_time = (last_open_time + 1) if last_open_time is not None else None
    klines = fetcher(symbol=symbol, interval=interval, limit=limit, start_time=start_time)

    inserted = store.insert_klines(klines)
    if klines:
        newest = max(k.open_time for k in klines)
        store.update_ingestion_state(symbol=symbol, interval=interval, last_open_time=newest)

    logger.info(
        "update_once",
        extra={
            "symbol": symbol,
            "interval": interval,
            "start_time": start_time,
            "fetched": len(klines),
            "inserted": inserted,
        },
    )
    return inserted


def run_loop(
    store: SQLiteStore,
    symbol: str,
    interval: str,
    every_seconds: int = 30,
    limit: int = 200,
    retention_days: int = RETENTION_DAYS,
    stop_event: threading.Event | None = None,
) -> None:
    stop_event = stop_event or threading.Event()
    logger.info(
        "updater_loop_started",
        extra={
            "symbol": symbol,
            "interval": interval,
            "every_seconds": every_seconds,
            "limit": limit,
            "retention_days": retention_days,
        },
    )

    while not stop_event.is_set():
        try:
            update_once(store=store, symbol=symbol, interval=interval, limit=limit)
            pruned = store.prune_klines(retention_days=retention_days)
            if pruned:
                logger.info("retention_pruned", extra={"rows_deleted": pruned, "retention_days": retention_days})
        except Exception:
            logger.exception("updater_iteration_failed")

        stop_event.wait(every_seconds)

    logger.info("updater_loop_stopped")
