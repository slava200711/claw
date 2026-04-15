from __future__ import annotations

import argparse
import signal
import threading

from src.core.config import DB_PATH, DEFAULT_INTERVAL, DEFAULT_LOOP_SECONDS, DEFAULT_SYMBOL, RETENTION_DAYS
from src.core.logging import setup_logging
from src.data.sqlite_store import SQLiteStore
from src.data.updater import run_loop, update_once


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbol", default=DEFAULT_SYMBOL)
    parser.add_argument("--interval", default=DEFAULT_INTERVAL)
    parser.add_argument("--loop-seconds", type=int, default=DEFAULT_LOOP_SECONDS)
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--retention-days", type=int, default=RETENTION_DAYS)
    parser.add_argument("--once", action="store_true")
    return parser.parse_args()


def main() -> None:
    setup_logging()
    args = parse_args()
    store = SQLiteStore(DB_PATH)

    if args.once:
        update_once(store=store, symbol=args.symbol, interval=args.interval, limit=args.limit)
        store.prune_klines(retention_days=args.retention_days)
        return

    stop_event = threading.Event()

    def _shutdown_handler(signum: int, _frame: object) -> None:
        _ = signum
        stop_event.set()

    signal.signal(signal.SIGINT, _shutdown_handler)
    signal.signal(signal.SIGTERM, _shutdown_handler)

    run_loop(
        store=store,
        symbol=args.symbol,
        interval=args.interval,
        every_seconds=args.loop_seconds,
        limit=args.limit,
        retention_days=args.retention_days,
        stop_event=stop_event,
    )


if __name__ == "__main__":
    main()
