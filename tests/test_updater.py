import tempfile
import unittest
from pathlib import Path

from src.data.models import Kline
from src.data.sqlite_store import SQLiteStore
from src.data.updater import update_once

SCHEMA = (Path(__file__).resolve().parents[1] / "sql" / "schema.sql").read_text(encoding="utf-8")


class UpdaterTests(unittest.TestCase):
    def test_update_once_uses_incremental_start_time(self) -> None:
        calls: list[int | None] = []

        def fake_fetcher(symbol: str, interval: str, limit: int, start_time: int | None):
            calls.append(start_time)
            if start_time is None:
                return [Kline(symbol, interval, 1000, 1999, 1, 2, 0.5, 1.5, 10, 15, 42)]
            return [Kline(symbol, interval, 2000, 2999, 1.5, 2.5, 1, 2, 11, 16, 45)]

        with tempfile.TemporaryDirectory() as tmp:
            store = SQLiteStore(Path(tmp) / "test.db")
            store.init_schema(SCHEMA)

            update_once(store=store, symbol="BTCUSDT", interval="1m", fetcher=fake_fetcher)
            update_once(store=store, symbol="BTCUSDT", interval="1m", fetcher=fake_fetcher)

        self.assertEqual(calls, [None, 1001])


if __name__ == "__main__":
    unittest.main()
