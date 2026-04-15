from __future__ import annotations

import argparse

from src.core.config import DB_PATH, DEFAULT_INTERVAL, DEFAULT_SYMBOL
from src.core.logging import setup_logging
from src.trading.trader import run_trader_once


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["test", "prod"], required=True)
    parser.add_argument("--symbol", default=DEFAULT_SYMBOL)
    parser.add_argument("--interval", default=DEFAULT_INTERVAL)
    parser.add_argument("--quantity", type=float, default=0.001)
    parser.add_argument("--short-window", type=int, default=5)
    parser.add_argument("--long-window", type=int, default=20)
    return parser.parse_args()


def main() -> None:
    setup_logging()
    args = parse_args()
    result = run_trader_once(
        db_path=DB_PATH,
        symbol=args.symbol,
        interval=args.interval,
        mode=args.mode,
        quantity=args.quantity,
        short_window=args.short_window,
        long_window=args.long_window,
    )

    if result is None:
        print("No trade signal (HOLD)")
    else:
        print(f"Executed {result.mode} order: {result.side} {result.quantity} {result.symbol} @ {result.price}, id={result.order_id}")


if __name__ == "__main__":
    main()
