from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class Tick:
    timestamp: datetime
    price: float
    size: float
    bid: Optional[float] = None
    ask: Optional[float] = None


@dataclass
class Bar:
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    last_ts: datetime

    def update_from_tick(self, tick: Tick) -> None:
        px = float(tick.price)
        self.high = max(self.high, px)
        self.low = min(self.low, px)
        self.close = px
        self.volume += float(tick.size)
        self.last_ts = tick.timestamp

    @property
    def typical_price(self) -> float:
        return (self.high + self.low + self.close) / 3.0
