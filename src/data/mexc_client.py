from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any, List
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from src.core.config import MEXC_API_KEY, MEXC_API_SECRET, MEXC_BASE_URL
from src.data.models import Kline


def fetch_klines(
    symbol: str,
    interval: str = "1m",
    limit: int = 200,
    start_time: int | None = None,
    retries: int = 3,
    backoff_seconds: float = 1.0,
) -> List[Kline]:
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    if start_time is not None:
        params["startTime"] = start_time

    payload = _request_json("GET", "/api/v3/klines", params=params, retries=retries, backoff_seconds=backoff_seconds)
    return _parse_payload(symbol=symbol, interval=interval, payload=payload)


def fetch_account_balances() -> list[dict[str, Any]]:
    if not MEXC_API_KEY or not MEXC_API_SECRET:
        return []

    params = _signed_params()
    payload = _request_json(
        "GET",
        "/api/v3/account",
        params=params,
        headers={"X-MEXC-APIKEY": MEXC_API_KEY},
        retries=2,
        backoff_seconds=1,
    )
    balances = payload.get("balances", []) if isinstance(payload, dict) else []
    return [b for b in balances if float(b.get("free", 0)) > 0 or float(b.get("locked", 0)) > 0]


def place_market_order(symbol: str, side: str, quantity: float) -> dict[str, Any]:
    if not MEXC_API_KEY or not MEXC_API_SECRET:
        raise RuntimeError("MEXC API key/secret are required for PROD orders")

    params = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
        **_signed_params(),
    }
    payload = _request_json(
        "POST",
        "/api/v3/order",
        params=params,
        headers={"X-MEXC-APIKEY": MEXC_API_KEY},
        retries=2,
        backoff_seconds=1,
    )
    return payload if isinstance(payload, dict) else {"raw": payload}


def _signed_params() -> dict[str, Any]:
    params = {"timestamp": int(time.time() * 1000)}
    query = urlencode(params)
    signature = hmac.new(MEXC_API_SECRET.encode("utf-8"), query.encode("utf-8"), hashlib.sha256).hexdigest()
    params["signature"] = signature
    return params


def _request_json(
    method: str,
    path: str,
    params: dict[str, Any],
    headers: dict[str, str] | None = None,
    retries: int = 3,
    backoff_seconds: float = 1.0,
) -> Any:
    url = f"{MEXC_BASE_URL}{path}?{urlencode(params)}"

    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            request = Request(url, headers=headers or {}, method=method)
            with urlopen(request, timeout=20) as response:  # nosec B310
                return json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(backoff_seconds * attempt)
            else:
                break

    raise RuntimeError(f"Failed API call {path} after {retries} attempts: {last_error}")


def _parse_payload(symbol: str, interval: str, payload: list) -> List[Kline]:
    rows: list[Kline] = []
    for row in payload:
        rows.append(
            Kline(
                symbol=symbol,
                interval=interval,
                open_time=row[0],
                open_price=float(row[1]),
                high_price=float(row[2]),
                low_price=float(row[3]),
                close_price=float(row[4]),
                base_volume=float(row[5]),
                close_time=row[6],
                quote_volume=float(row[7]),
                trades_count=int(row[8]),
            )
        )
    return rows
