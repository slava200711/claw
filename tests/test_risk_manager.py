import tempfile
import time
import unittest
from pathlib import Path

from src.data.sqlite_store import SQLiteStore
from src.trading.risk_manager import RiskManager

SCHEMA = (Path(__file__).resolve().parents[1] / "sql" / "schema.sql").read_text(encoding="utf-8")


class RiskManagerTests(unittest.TestCase):
    def test_blocks_on_max_position_size(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SQLiteStore(Path(tmp) / "test.db")
            store.init_schema(SCHEMA)
            rm = RiskManager(max_position_size=0.01)
            d = rm.pre_trade_check(store=store, mode="test", quantity=0.02)
            self.assertFalse(d.allowed)
            self.assertEqual(d.reason, "max_position_size_exceeded")

    def test_cooldown_after_loss_streak(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SQLiteStore(Path(tmp) / "test.db")
            store.init_schema(SCHEMA)
            rm = RiskManager(loss_streak_limit=2, cooldown_seconds=60)
            rm.post_trade_update(store=store, mode="test", pnl=-10)
            rm.post_trade_update(store=store, mode="test", pnl=-5)
            state = store.get_risk_state("test")
            self.assertGreater(state["cooldown_until"], int(time.time() * 1000))

    def test_emergency_stop_on_daily_loss(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SQLiteStore(Path(tmp) / "test.db")
            store.init_schema(SCHEMA)
            now_ms = int(time.time() * 1000)
            store.record_trade("test", "BTCUSDT", "SELL", 0.01, 50000, now_ms, pnl=-120)
            rm = RiskManager(daily_loss_limit=100)
            rm.post_trade_update(store=store, mode="test", pnl=-120)
            state = store.get_risk_state("test")
            self.assertEqual(state["emergency_stop"], 1)


if __name__ == "__main__":
    unittest.main()
