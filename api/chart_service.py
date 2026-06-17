from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from StrategyBT.api.record_parser import parse_trades_csv
from StrategyBT.api.schemas import BarPoint, ChartMarker, ChartResponse, TradeRecord
from StrategyBT.data.bar_builder import BarBuilder
from StrategyBT.data.tick_loader import iter_ticks_from_df, load_ticks_dataframe
from StrategyBT.data.types import Bar
from StrategyBT.micro.indicators import StreamingIndicators
def _to_unix(ts: datetime) -> int:
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return int(ts.timestamp())


def _parse_iso(ts_str: str) -> datetime:
    return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))


def ticks_to_bars(
    tick_csv: Path,
    date: str,
    start_time: str = "06:00",
    end_time: str = "10:00",
    interval_seconds: int = 60,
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


def _align_marker_time(event_unix: int, bar_times: list[int]) -> int:
    if not bar_times:
        return event_unix
    return min(bar_times, key=lambda t: abs(t - event_unix))


def trades_to_markers(trades: list[TradeRecord], bar_times: list[int]) -> list[ChartMarker]:
    markers: list[ChartMarker] = []
    for trade in trades:
        entry_unix = _to_unix(_parse_iso(trade.entry_time))
        exit_unix = _to_unix(_parse_iso(trade.exit_time))
        entry_t = _align_marker_time(entry_unix, bar_times)
        exit_t = _align_marker_time(exit_unix, bar_times)
        markers.append(
            ChartMarker(
                time=entry_t,
                position="belowBar",
                color="#26a69a",
                shape="arrowUp",
                text=f"Buy @{trade.entry_price:.2f}",
            )
        )
        exit_color = "#26a69a" if trade.net_pnl >= 0 else "#ef5350"
        markers.append(
            ChartMarker(
                time=exit_t,
                position="aboveBar",
                color=exit_color,
                shape="arrowDown",
                text=f"Sell @{trade.exit_price:.2f} ({trade.exit_reason})",
            )
        )
    markers.sort(key=lambda m: m.time)
    return markers


def build_chart_response(
    symbol: str,
    date: str,
    tick_csv: Path,
    trades: list[TradeRecord],
    config: dict[str, Any] | None = None,
    record_id: str | None = None,
    start_time: str = "06:00",
    end_time: str = "10:00",
) -> ChartResponse:
    bars = ticks_to_bars(tick_csv, date, start_time, end_time)
    bar_times = [b.time for b in bars]
    markers = trades_to_markers(trades, bar_times)
    return ChartResponse(
        symbol=symbol.upper(),
        date=date,
        record_id=record_id,
        bars=bars,
        markers=markers,
        trades=trades,
        config=config or {},
    )


def load_chart_from_record(
    symbol: str,
    date: str,
    tick_csv: Path,
    record_csv: Path,
    start_time: str = "06:00",
    end_time: str = "10:00",
) -> ChartResponse:
    trades, config = parse_trades_csv(record_csv)
    filtered = [t for t in trades if t.symbol.upper() == symbol.upper() and t.date == date]
    if not filtered and trades:
        filtered = trades
    from StrategyBT.api.record_parser import record_id_from_path

    return build_chart_response(
        symbol=symbol,
        date=date,
        tick_csv=tick_csv,
        trades=filtered,
        config=config,
        record_id=record_id_from_path(record_csv),
        start_time=start_time,
        end_time=end_time,
    )
