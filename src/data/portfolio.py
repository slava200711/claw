from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


def get_virtual_balances_df(db_path: Path) -> pd.DataFrame:
    con = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        """
        SELECT asset, free, locked, (free + locked) AS total, updated_at
        FROM virtual_balances
        ORDER BY total DESC
        """,
        con,
    )
    con.close()
    return df


def get_trade_summary_df(db_path: Path) -> pd.DataFrame:
    con = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        """
        SELECT
            mode,
            symbol,
            SUM(CASE WHEN side = 'BUY' THEN quantity ELSE 0 END) AS bought_qty,
            SUM(CASE WHEN side = 'SELL' THEN quantity ELSE 0 END) AS sold_qty,
            SUM(CASE WHEN side = 'BUY' THEN quantity * price ELSE 0 END) AS bought_quote,
            SUM(CASE WHEN side = 'SELL' THEN quantity * price ELSE 0 END) AS sold_quote,
            SUM(pnl) AS total_pnl,
            COUNT(*) AS trades_count
        FROM trades
        GROUP BY mode, symbol
        ORDER BY symbol, mode
        """,
        con,
    )
    con.close()
    return df


def get_trade_history_df(db_path: Path, limit: int = 200) -> pd.DataFrame:
    con = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        """
        SELECT
            datetime(trade_time / 1000, 'unixepoch') AS ts,
            mode,
            symbol,
            side,
            quantity,
            price,
            pnl
        FROM trades
        ORDER BY trade_time DESC
        LIMIT ?
        """,
        con,
        params=(limit,),
    )
    con.close()
    return df


def get_pnl_by_mode(db_path: Path) -> pd.DataFrame:
    con = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        """
        SELECT mode, SUM(pnl) AS pnl_total
        FROM trades
        GROUP BY mode
        ORDER BY mode
        """,
        con,
    )
    con.close()
    return df


def get_symbol_close_df(db_path: Path, symbol: str, interval: str, limit: int = 300) -> pd.DataFrame:
    con = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        """
        SELECT datetime(open_time / 1000, 'unixepoch') AS ts, close_price
        FROM klines
        WHERE symbol = ? AND interval = ?
        ORDER BY open_time DESC
        LIMIT ?
        """,
        con,
        params=(symbol, interval, limit),
    )
    con.close()
    return df.sort_values("ts")
