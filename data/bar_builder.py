from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from .types import Bar, Tick

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def floor_to_interval(ts: datetime, interval_seconds: int) -> datetime:
    """Floor a datetime to the start of its interval bucket (epoch-aligned).

    Works for any interval (e.g. 10s, 60s) by computing seconds since the
    Unix epoch, in contrast to second-of-minute flooring which breaks for
    sub-minute intervals.
    """
    if interval_seconds <= 0:
        interval_seconds = 60
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    total = int((ts - _EPOCH).total_seconds())
    floored = (total // interval_seconds) * interval_seconds
    return _EPOCH + timedelta(seconds=floored)


@dataclass
class BarBuilder:
    """Aggregate ticks into OHLCV bars."""

    interval_seconds: int = 60
    current_bar: Optional[Bar] = None

    def update(self, tick: Tick) -> tuple[Optional[Bar], Bar]:
        interval = max(1, int(self.interval_seconds))
        ot = floor_to_interval(tick.timestamp, interval)

        if self.current_bar is None:
            px = float(tick.price)
            self.current_bar = Bar(
                open_time=ot,
                open=px,
                high=px,
                low=px,
                close=px,
                volume=float(tick.size),
                last_ts=tick.timestamp,
            )
            return None, self.current_bar

        if ot == self.current_bar.open_time:
            self.current_bar.update_from_tick(tick)
            return None, self.current_bar

        closed = self.current_bar
        px = float(tick.price)
        self.current_bar = Bar(
            open_time=ot,
            open=px,
            high=px,
            low=px,
            close=px,
            volume=float(tick.size),
            last_ts=tick.timestamp,
        )
        return closed, self.current_bar
