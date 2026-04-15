from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class TradeSignal:
    action: str  # BUY | SELL | HOLD
    reason: str


def sma_signal(closes: list[float], short_window: int = 5, long_window: int = 20) -> TradeSignal:
    if len(closes) < long_window:
        return TradeSignal(action="HOLD", reason="not_enough_data")

    short_sma = sum(closes[-short_window:]) / short_window
    long_sma = sum(closes[-long_window:]) / long_window

    if short_sma > long_sma:
        return TradeSignal(action="BUY", reason=f"short_sma({short_sma:.4f})>long_sma({long_sma:.4f})")
    if short_sma < long_sma:
        return TradeSignal(action="SELL", reason=f"short_sma({short_sma:.4f})<long_sma({long_sma:.4f})")
    return TradeSignal(action="HOLD", reason="sma_equal")
