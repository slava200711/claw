from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from src.core.config import (
    RISK_COOLDOWN_SECONDS,
    RISK_DAILY_LOSS_LIMIT,
    RISK_EMERGENCY_STOP,
    RISK_LOSS_STREAK_LIMIT,
    RISK_MAX_POSITION_SIZE,
)
from src.data.sqlite_store import SQLiteStore

logger = logging.getLogger(__name__)
audit_logger = logging.getLogger("trade.audit")


@dataclass(slots=True)
class RiskDecision:
    allowed: bool
    reason: str


class RiskManager:
    def __init__(
        self,
        daily_loss_limit: float = RISK_DAILY_LOSS_LIMIT,
        max_position_size: float = RISK_MAX_POSITION_SIZE,
        loss_streak_limit: int = RISK_LOSS_STREAK_LIMIT,
        cooldown_seconds: int = RISK_COOLDOWN_SECONDS,
        emergency_stop: bool = RISK_EMERGENCY_STOP,
    ):
        self.daily_loss_limit = daily_loss_limit
        self.max_position_size = max_position_size
        self.loss_streak_limit = loss_streak_limit
        self.cooldown_seconds = cooldown_seconds
        self.emergency_stop = emergency_stop

    def pre_trade_check(self, store: SQLiteStore, mode: str, quantity: float) -> RiskDecision:
        if self.emergency_stop:
            return RiskDecision(False, "emergency_stop_env")

        if quantity > self.max_position_size:
            return RiskDecision(False, "max_position_size_exceeded")

        state = store.get_risk_state(mode)
        now_ms = int(time.time() * 1000)
        if state["emergency_stop"] == 1:
            return RiskDecision(False, "emergency_stop_state")
        if state["cooldown_until"] > now_ms:
            return RiskDecision(False, "cooldown_active")

        day_loss = store.get_today_loss(mode)
        if day_loss >= self.daily_loss_limit:
            return RiskDecision(False, "daily_loss_limit_reached")

        decision = RiskDecision(True, "ok")
        logger.info("risk_pre_trade_ok", extra={"mode": mode, "quantity": quantity})
        return decision

    def post_trade_update(self, store: SQLiteStore, mode: str, pnl: float) -> None:
        state = store.get_risk_state(mode)
        losses = state["consecutive_losses"]

        if pnl < 0:
            losses += 1
        elif pnl > 0:
            losses = 0

        cooldown_until = state["cooldown_until"]
        emergency_stop = state["emergency_stop"]

        if losses >= self.loss_streak_limit:
            cooldown_until = int(time.time() * 1000) + self.cooldown_seconds * 1000

        day_loss = store.get_today_loss(mode)
        if day_loss >= self.daily_loss_limit:
            emergency_stop = 1

        store.set_risk_state(mode, consecutive_losses=losses, cooldown_until=cooldown_until, emergency_stop=emergency_stop)
        audit_logger.info(
            "risk_state_updated",
            extra={
                "mode": mode,
                "pnl": pnl,
                "consecutive_losses": losses,
                "cooldown_until": cooldown_until,
                "emergency_stop": emergency_stop,
                "day_loss": day_loss,
            },
        )
