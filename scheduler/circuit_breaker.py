import logging
from datetime import datetime, timedelta
from enum import Enum

logger = logging.getLogger(__name__)


class BreakerState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    """수집기별 독립 서킷 브레이커."""

    def __init__(self, source: str, cooldown_minutes: int = 30):
        self.source = source
        self.state = BreakerState.CLOSED
        self.cooldown = timedelta(minutes=cooldown_minutes)
        self.opened_at: datetime | None = None

    def trip(self, reason: str):
        self.state = BreakerState.OPEN
        self.opened_at = datetime.now()
        logger.warning(f"[{self.source}] 서킷 OPEN — {reason}")

    def can_execute(self) -> bool:
        if self.state == BreakerState.CLOSED:
            return True
        if self.state == BreakerState.OPEN:
            if datetime.now() - self.opened_at >= self.cooldown:
                self.state = BreakerState.HALF_OPEN
                logger.info(f"[{self.source}] 서킷 HALF_OPEN — 재시도 1회 허용")
                return True
            return False
        return True  # HALF_OPEN → 1회 시도 허용

    def on_success(self):
        if self.state != BreakerState.CLOSED:
            logger.info(f"[{self.source}] 서킷 CLOSED 복귀")
        self.state = BreakerState.CLOSED
        self.opened_at = None

    def on_failure(self):
        if self.state == BreakerState.HALF_OPEN:
            self.trip("half_open retry failed")
