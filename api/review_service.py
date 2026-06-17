from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from StrategyBT.api.real_trade_parser import parse_real_trades
from StrategyBT.api.schemas import (
    BarPoint,
    Level2Snapshot,
    RealTrade,
    ReviewSnapshot,
)
from StrategyBT.data.bar_builder import BarBuilder
from StrategyBT.data.level2_loader import Level2Loader
from StrategyBT.data.tick_loader import iter_ticks_from_df, load_ticks_dataframe
from StrategyBT.data.types import Bar
from StrategyBT.micro.indicators import StreamingIndicators

# Window around each trade event used to fetch Level 2 snapshots.
L2_TOLERANCE_SEC = 2


def _to_unix(ts: datetime) -> int:
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return int(ts.timestamp())


def _parse_iso(ts_str: str) -> datetime:
    return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))


def _bar_to_point(bar: Bar, row: Any | None = None) -> BarPoint:
    ts = bar.open_time
    if hasattr(ts, "to_pydatetime"):
        ts = ts.to_pydatetime()

    ema_9 = row.EMA_9 if row else None
    vwap = row.VWAP if row else None
    macd = row.MACD if row else None
    macd_signal = row.MACD_Signal if row else None
    vol_ma = row.VOL_MA_20 if row else None
    macd_hist = None
    if macd is not None and macd_signal is not None:
        macd_hist = float(macd) - float(macd_signal)

    return BarPoint(
        time=_to_unix(ts),
        open=float(bar.open),
        high=float(bar.high),
        low=float(bar.low),
        close=float(bar.close),
        volume=float(bar.volume),
        ema_9=float(ema_9) if ema_9 is not None else None,
        vwap=float(vwap) if vwap is not None else None,
        macd=float(macd) if macd is not None else None,
        macd_signal=float(macd_signal) if macd_signal is not None else None,
        macd_hist=macd_hist,
        vol_ma=float(vol_ma) if vol_ma is not None else None,
    )


def _build_bars(
    tick_csv: Path,
    date: str,
    start_time: str,
    end_time: str,
    interval_seconds: int,
) -> list[BarPoint]:
    df = load_ticks_dataframe(tick_csv, start_time, end_time, date=date)
    builder = BarBuilder(interval_seconds=interval_seconds)
    indicators = StreamingIndicators()
    bars: list[BarPoint] = []

    for tick in iter_ticks_from_df(df):
        closed, _current = builder.update(tick)
        if closed is not None:
            row = indicators.update(closed)
            bars.append(_bar_to_point(closed, row))

    if builder.current_bar is not None:
        row = indicators.update(builder.current_bar)
        bars.append(_bar_to_point(builder.current_bar, row))

    return bars


def _collect_l2_snapshots(
    trades: list[RealTrade],
    l2_df: Any,
    loader: Level2Loader,
) -> dict[str, Level2Snapshot]:
    snapshots: dict[str, Level2Snapshot] = {}
    if l2_df is None or l2_df.empty:
        return snapshots
    for trade in trades:
        for label, ts_str in (("entry", trade.entry_time), ("exit", trade.exit_time)):
            key = f"{label}:{ts_str}"
            if key in snapshots:
                continue
            target = _to_unix(_parse_iso(ts_str))
            snap = loader.snapshot_at(l2_df, target, tolerance_sec=L2_TOLERANCE_SEC)
            if snap is not None:
                snapshots[key] = snap
    return snapshots


def build_review_response(
    symbol: str,
    trade_csv: Path,
    tick_csv: Optional[Path],
    l2_csv: Optional[Path] = None,
    start_time: str = "06:00",
    end_time: str = "10:00",
) -> ReviewSnapshot:
    symbol = symbol.upper()
    trades = parse_real_trades(trade_csv, symbol=symbol)
    trade_date = trades[0].trade_date if trades else ""

    missing_tick = tick_csv is None or not tick_csv.exists()
    bars_10s: list[BarPoint] = []
    bars_1m: list[BarPoint] = []
    level2: dict[str, Level2Snapshot] = {}
    has_level2 = False

    if not missing_tick:
        bars_10s = _build_bars(tick_csv, trade_date, start_time, end_time, interval_seconds=10)
        bars_1m = _build_bars(tick_csv, trade_date, start_time, end_time, interval_seconds=60)

    if l2_csv is not None and l2_csv.exists():
        loader = Level2Loader(l2_csv.parent)
        # Limit L2 load to the span of trades plus padding to keep memory bounded.
        if trades:
            first_ts = _to_unix(_parse_iso(min(t.entry_time for t in trades))) - 30
            last_ts = _to_unix(_parse_iso(max(t.exit_time for t in trades))) + 30
            l2_df = loader.load_snapshots(l2_csv, start_unix=first_ts, end_unix=last_ts)
        else:
            l2_df = loader.load_snapshots(l2_csv)
        level2 = _collect_l2_snapshots(trades, l2_df, loader)
        has_level2 = bool(level2)

    return ReviewSnapshot(
        symbol=symbol,
        trade_date=trade_date,
        trade_file=trade_csv.name,
        trades=trades,
        bars_10s=bars_10s,
        bars_1m=bars_1m,
        level2=level2,
        has_level2=has_level2,
        missing_tick_file=missing_tick,
    )
