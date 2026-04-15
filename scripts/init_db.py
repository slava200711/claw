from pathlib import Path

from src.core.config import BASE_DIR, DB_PATH
from src.data.sqlite_store import SQLiteStore


def main() -> None:
    schema_path = Path(BASE_DIR) / "sql" / "schema.sql"
    schema_sql = schema_path.read_text(encoding="utf-8")
    store = SQLiteStore(DB_PATH)
    store.init_schema(schema_sql)
    print(f"Initialized DB: {DB_PATH}")


if __name__ == "__main__":
    main()
