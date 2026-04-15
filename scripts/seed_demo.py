import time

from src.core.config import DB_PATH
from src.data.sqlite_store import SQLiteStore


def main() -> None:
    store = SQLiteStore(DB_PATH)

    store.upsert_virtual_balance("USDT", 100.0, 0)
    store.upsert_virtual_balance("BTC", 0.23, 0)
    store.upsert_virtual_balance("ETH", 2.5, 0)

    now_ms = int(time.time() * 1000)
    store.record_trade("test", "BTCUSDT", "BUY", 0.1, 65000, now_ms)
    store.record_trade("test", "ETHUSDT", "BUY", 1.0, 3100, now_ms)
    store.record_trade("real", "BTCUSDT", "BUY", 0.05, 64000, now_ms)

    print("Seeded virtual balances and demo trades")


if __name__ == "__main__":
    main()
