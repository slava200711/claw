import tempfile
import time
import unittest
from pathlib import Path

from src.data.models import Kline
from src.data.sqlite_store import SQLiteStore

SCHEMA = (Path(__file__).resolve().parents[1] / "sql" / "schema.sql").read_text(encoding="utf-8")


class RetentionAndHealthTests(unittest.TestCase):
    def test_prune_klines_and_health_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SQLiteStore(Path(tmp) / "test.db")
            store.init_schema(SCHEMA)

            now_ms = int(time.time() * 1000)
            old_ms = now_ms - 40 * 86400 * 1000

            store.insert_klines(
                [
                    Kline("BTCUSDT", "1m", old_ms, old_ms + 59_000, 1, 1, 1, 1, 1, 1, 1),
                    Kline("BTCUSDT", "1m", now_ms, now_ms + 59_000, 1, 1, 1, 1, 1, 1, 1),
                ]
            )
            store.update_ingestion_state("BTCUSDT", "1m", now_ms)

            deleted = store.prune_klines(retention_days=30)
            self.assertEqual(deleted, 1)

            snap = store.health_snapshot()
            self.assertEqual(snap["kline_count"], 1)
            self.assertEqual(snap["latest_symbol"], "BTCUSDT")


if __name__ == "__main__":
    unittest.main()
