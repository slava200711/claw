from dataclasses import dataclass


@dataclass(slots=True)
class Kline:
    symbol: str
    interval: str
    open_time: int
    close_time: int
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    base_volume: float
    quote_volume: float
    trades_count: int
