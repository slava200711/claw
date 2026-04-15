from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from src.core.config import DB_PATH, HEALTH_HOST, HEALTH_PORT
from src.data.sqlite_store import SQLiteStore


class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        if self.path != "/health":
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"not found")
            return

        store = SQLiteStore(DB_PATH)
        snapshot = store.health_snapshot()
        payload = {
            "status": "ok",
            "db_path": str(DB_PATH),
            "snapshot": snapshot,
        }

        data = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        _ = (format, args)


def run_health_server(host: str = HEALTH_HOST, port: int = HEALTH_PORT) -> None:
    server = ThreadingHTTPServer((host, port), _HealthHandler)
    print(f"Health server listening on http://{host}:{port}/health")
    server.serve_forever()
