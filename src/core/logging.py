from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from src.core.config import LOG_JSON, LOG_LEVEL, TRADE_AUDIT_LOG

_STANDARD_ATTRS = {
    "name",
    "msg",
    "args",
    "levelname",
    "levelno",
    "pathname",
    "filename",
    "module",
    "exc_info",
    "exc_text",
    "stack_info",
    "lineno",
    "funcName",
    "created",
    "msecs",
    "relativeCreated",
    "thread",
    "threadName",
    "processName",
    "process",
    "message",
    "asctime",
}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        extras = {k: v for k, v in record.__dict__.items() if k not in _STANDARD_ATTRS}
        if extras:
            payload["context"] = extras

        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def setup_logging(level: str | int = LOG_LEVEL, json_mode: bool = LOG_JSON) -> None:
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)

    stream_handler = logging.StreamHandler()
    if json_mode:
        stream_handler.setFormatter(JsonFormatter())
    else:
        stream_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
    root.addHandler(stream_handler)

    if TRADE_AUDIT_LOG:
        audit_path = Path(TRADE_AUDIT_LOG)
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        trade_handler = RotatingFileHandler(audit_path, maxBytes=5_000_000, backupCount=5, encoding="utf-8")
        trade_handler.setFormatter(JsonFormatter())

        trade_logger = logging.getLogger("trade.audit")
        trade_logger.handlers.clear()
        trade_logger.addHandler(trade_handler)
        trade_logger.setLevel(level)
        trade_logger.propagate = False
