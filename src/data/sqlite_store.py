from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from src.data.models import Kline


class SQLiteStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path

    def connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.db_path)
        con.execute("PRAGMA journal_mode=WAL;")
        con.execute("PRAGMA synchronous=NORMAL;")
        return con

    def init_schema(self, schema_sql: str) -> None:
        with self.connect() as con:
            con.executescript(schema_sql)

    def insert_klines(self, klines: list[Kline]) -> int:
        if not klines:
            return 0

        with self.connect() as con:
            cur = con.executemany(
                """
                INSERT OR IGNORE INTO klines (
                    symbol, interval, open_time, close_time,
                    open_price, high_price, low_price, close_price,
                    base_volume, quote_volume, trades_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        k.symbol,
                        k.interval,
                        k.open_time,
                        k.close_time,
                        k.open_price,
                        k.high_price,
                        k.low_price,
                        k.close_price,
                        k.base_volume,
                        k.quote_volume,
                        k.trades_count,
                    )
                    for k in klines
                ],
            )
        return cur.rowcount

    def get_last_open_time(self, symbol: str, interval: str) -> int | None:
        with self.connect() as con:
            row = con.execute(
                """
                SELECT open_time
                FROM klines
                WHERE symbol = ? AND interval = ?
                ORDER BY open_time DESC
                LIMIT 1
                """,
                (symbol, interval),
            ).fetchone()
        return int(row[0]) if row else None

    def update_ingestion_state(self, symbol: str, interval: str, last_open_time: int) -> None:
        with self.connect() as con:
            con.execute(
                """
                INSERT INTO ingestion_state(symbol, interval, last_open_time)
                VALUES (?, ?, ?)
                ON CONFLICT(symbol, interval)
                DO UPDATE SET
                    last_open_time = excluded.last_open_time,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (symbol, interval, last_open_time),
            )

    def prune_klines(self, retention_days: int) -> int:
        if retention_days <= 0:
            return 0

        cutoff_ms = int((time.time() - retention_days * 86400) * 1000)
        with self.connect() as con:
            cur = con.execute("DELETE FROM klines WHERE open_time < ?", (cutoff_ms,))
        return cur.rowcount

    def upsert_virtual_balance(self, asset: str, free: float, locked: float = 0.0) -> None:
        with self.connect() as con:
            con.execute(
                """
                INSERT INTO virtual_balances(asset, free, locked)
                VALUES (?, ?, ?)
                ON CONFLICT(asset)
                DO UPDATE SET
                    free = excluded.free,
                    locked = excluded.locked,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (asset, free, locked),
            )

    def record_trade(
        self,
        mode: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        trade_time: int,
        pnl: float = 0.0,
    ) -> None:
        with self.connect() as con:
            con.execute(
                """
                INSERT INTO trades(mode, symbol, side, quantity, price, pnl, trade_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (mode, symbol, side, quantity, price, pnl, trade_time),
            )

    def get_last_buy_price(self, mode: str, symbol: str) -> float | None:
        with self.connect() as con:
            row = con.execute(
                """
                SELECT price FROM trades
                WHERE mode = ? AND symbol = ? AND side = 'BUY'
                ORDER BY trade_time DESC
                LIMIT 1
                """,
                (mode, symbol),
            ).fetchone()
        return float(row[0]) if row else None

    def get_today_loss(self, mode: str) -> float:
        now_ms = int(time.time() * 1000)
        day_start_ms = now_ms - (now_ms % 86_400_000)
        with self.connect() as con:
            row = con.execute(
                """
                SELECT COALESCE(SUM(CASE WHEN pnl < 0 THEN -pnl ELSE 0 END), 0)
                FROM trades
                WHERE mode = ? AND trade_time >= ?
                """,
                (mode, day_start_ms),
            ).fetchone()
        return float(row[0])

    def get_risk_state(self, mode: str) -> dict[str, int]:
        with self.connect() as con:
            row = con.execute(
                "SELECT consecutive_losses, cooldown_until, emergency_stop FROM risk_state WHERE mode = ?",
                (mode,),
            ).fetchone()
            if row is None:
                con.execute("INSERT INTO risk_state(mode) VALUES (?)", (mode,))
                return {"consecutive_losses": 0, "cooldown_until": 0, "emergency_stop": 0}
        return {"consecutive_losses": int(row[0]), "cooldown_until": int(row[1]), "emergency_stop": int(row[2])}

    def set_risk_state(self, mode: str, consecutive_losses: int, cooldown_until: int, emergency_stop: int) -> None:
        with self.connect() as con:
            con.execute(
                """
                INSERT INTO risk_state(mode, consecutive_losses, cooldown_until, emergency_stop)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(mode)
                DO UPDATE SET
                    consecutive_losses = excluded.consecutive_losses,
                    cooldown_until = excluded.cooldown_until,
                    emergency_stop = excluded.emergency_stop,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (mode, consecutive_losses, cooldown_until, emergency_stop),
            )

    def health_snapshot(self) -> dict[str, int | str | None]:
        with self.connect() as con:
            kline_count = con.execute("SELECT COUNT(*) FROM klines").fetchone()[0]
            state_row = con.execute(
                "SELECT symbol, interval, last_open_time, updated_at FROM ingestion_state ORDER BY updated_at DESC LIMIT 1"
            ).fetchone()

        latest_symbol = state_row[0] if state_row else None
        latest_interval = state_row[1] if state_row else None
        latest_open_time = state_row[2] if state_row else None
        latest_state_updated_at = state_row[3] if state_row else None

        return {
            "kline_count": kline_count,
            "latest_symbol": latest_symbol,
            "latest_interval": latest_interval,
            "latest_open_time": latest_open_time,
            "latest_state_updated_at": latest_state_updated_at,
        }
