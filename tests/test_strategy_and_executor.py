import tempfile
import unittest
from pathlib import Path

from src.data.sqlite_store import SQLiteStore
from src.trading.executor import execute_test_order
from src.trading.strategy import sma_signal

SCHEMA = (Path(__file__).resolve().parents[1] / "sql" / "schema.sql").read_text(encoding="utf-8")


class StrategyExecutorTests(unittest.TestCase):
    def test_sma_signal_buy(self) -> None:
        closes = [1] * 20 + [2, 2, 2, 2, 2]
        signal = sma_signal(closes=closes, short_window=5, long_window=20)
        self.assertEqual(signal.action, "BUY")

    def test_execute_test_order_updates_balances(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SQLiteStore(Path(tmp) / "test.db")
            store.init_schema(SCHEMA)
            store.upsert_virtual_balance("USDT", 1000.0, 0)
            store.upsert_virtual_balance("BTC", 0.0, 0)

            result = execute_test_order(store=store, symbol="BTCUSDT", side="BUY", quantity=0.01, price=50000)
            self.assertEqual(result.mode, "test")

            with store.connect() as con:
                usdt = con.execute("SELECT free FROM virtual_balances WHERE asset='USDT'").fetchone()[0]
                btc = con.execute("SELECT free FROM virtual_balances WHERE asset='BTC'").fetchone()[0]
                trade_count = con.execute("SELECT COUNT(*) FROM trades WHERE mode='test'").fetchone()[0]

            self.assertAlmostEqual(usdt, 500.0, places=6)
            self.assertAlmostEqual(btc, 0.01, places=6)
            self.assertEqual(trade_count, 1)


if __name__ == "__main__":
    unittest.main()
