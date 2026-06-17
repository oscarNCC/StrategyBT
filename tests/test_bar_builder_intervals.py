from __future__ import annotations

from datetime import datetime, timezone

from StrategyBT.data.bar_builder import BarBuilder, floor_to_interval
from StrategyBT.data.types import Tick


def _ts(h: int, m: int, s: int) -> datetime:
    return datetime(2026, 6, 12, h, m, s, tzinfo=timezone.utc)


def test_floor_60_seconds_aligns_to_minute() -> None:
    assert floor_to_interval(_ts(13, 30, 45), 60) == _ts(13, 30, 0)
    assert floor_to_interval(_ts(9, 46, 0), 60) == _ts(9, 46, 0)


def test_floor_10_seconds_crosses_minute_boundary() -> None:
    assert floor_to_interval(_ts(13, 30, 45), 10) == _ts(13, 30, 40)
    assert floor_to_interval(_ts(13, 31, 5), 10) == _ts(13, 31, 0)
    assert floor_to_interval(_ts(13, 31, 9), 10) == _ts(13, 31, 0)
    assert floor_to_interval(_ts(13, 31, 10), 10) == _ts(13, 31, 10)


def test_floor_handles_naive_datetime() -> None:
    naive = datetime(2026, 6, 12, 13, 30, 45)
    floored = floor_to_interval(naive, 10)
    assert floored == datetime(2026, 6, 12, 13, 30, 40, tzinfo=timezone.utc)


def test_ten_second_bars_group_correctly() -> None:
    builder = BarBuilder(interval_seconds=10)
    ticks = [
        (_ts(9, 45, 51), 3.82, 80),
        (_ts(9, 45, 55), 3.83, 10),
        (_ts(9, 46, 2), 3.81, 20),
        (_ts(9, 46, 7), 3.80, 5),
    ]
    closed_bars = []
    for ts, price, size in ticks:
        closed, _ = builder.update(Tick(timestamp=ts, price=price, size=size))
        if closed is not None:
            closed_bars.append(closed)

    assert len(closed_bars) == 1
    bar_50s = closed_bars[0]
    assert bar_50s.open_time == _ts(9, 45, 50)
    assert bar_50s.open == 3.82
    assert bar_50s.high == 3.83
    assert bar_50s.close == 3.83
    assert bar_50s.volume == 90

    assert builder.current_bar is not None
    assert builder.current_bar.open_time == _ts(9, 46, 0)
    assert builder.current_bar.open == 3.81


def test_naive_timestamps_supported() -> None:
    builder = BarBuilder(interval_seconds=10)
    closed, current = builder.update(
        Tick(timestamp=datetime(2026, 6, 12, 9, 45, 51), price=3.82, size=80)
    )
    assert closed is None
    assert current.open_time == datetime(2026, 6, 12, 9, 45, 50, tzinfo=timezone.utc)
