import tempfile
import unittest
from pathlib import Path

from src.data.models import Kline
from src.data.sqlite_store import SQLiteStore

SCHEMA = (Path(__file__).resolve().parents[1] / "sql" / "schema.sql").read_text(encoding="utf-8")


class SQLiteStoreTests(unittest.TestCase):
    def test_insert_and_get_last_open_time(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = SQLiteStore(Path(tmp) / "test.db")
            store.init_schema(SCHEMA)

            rows = [
                Kline("BTCUSDT", "1m", 1000, 1999, 1, 2, 0.5, 1.5, 10, 15, 42),
                Kline("BTCUSDT", "1m", 2000, 2999, 1.5, 2.5, 1, 2, 11, 16, 45),
            ]
            inserted = store.insert_klines(rows)

            self.assertEqual(inserted, 2)
            self.assertEqual(store.get_last_open_time("BTCUSDT", "1m"), 2000)


if __name__ == "__main__":
    unittest.main()
