from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from StrategyBT.data.types import Bar


def _ema_alpha(span: int) -> float:
    return 2.0 / (span + 1.0)


@dataclass
class IndicatorRow:
    """Snapshot of all indicator values at a bar close."""

    price: float
    volume: float
    bar_time: object
    VWAP: Optional[float] = None
    EMA_9: Optional[float] = None
    EMA_20: Optional[float] = None
    EMA_200: Optional[float] = None
    EMA_9_slope: Optional[float] = None
    EMA_20_slope: Optional[float] = None
    MACD: Optional[float] = None
    MACD_Signal: Optional[float] = None
    MACD_bullish: Optional[bool] = None
    VOL_MA_20: Optional[float] = None

    def get(self, name: str) -> Optional[float]:
        val = getattr(self, name, None)
        if val is None and name == "price":
            return self.price
        if val is None and name == "volume":
            return self.volume
        return val if not isinstance(val, bool) else None


@dataclass
class StreamingIndicators:
    """
    Incremental indicator updates on each 1min bar close.
    Formulas align with group_d_indicators.py (typical-price VWAP, ewm adjust=False).
    """

    vol_ma_period: int = 20
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9

    _current_date: Optional[date] = None
    _cum_tpv: float = 0.0
    _cum_vol: float = 0.0
    _ema9: Optional[float] = None
    _ema20: Optional[float] = None
    _ema200: Optional[float] = None
    _prev_ema9: Optional[float] = None
    _prev_ema20: Optional[float] = None
    _prev_bar_time: Optional[object] = None
    _ema_fast: Optional[float] = None
    _ema_slow: Optional[float] = None
    _macd_signal: Optional[float] = None
    _volume_window: deque[float] = field(default_factory=lambda: deque(maxlen=20))
    last_row: Optional[IndicatorRow] = None

    def __post_init__(self) -> None:
        if not self._volume_window.maxlen:
            self._volume_window = deque(maxlen=self.vol_ma_period)

    def _reset_daily(self, bar: Bar) -> None:
        bar_date = bar.open_time.date()
        if self._current_date != bar_date:
            self._current_date = bar_date
            self._cum_tpv = 0.0
            self._cum_vol = 0.0

    def _update_ema(self, prev: Optional[float], close: float, span: int) -> float:
        if prev is None:
            return close
        alpha = _ema_alpha(span)
        return alpha * close + (1.0 - alpha) * prev

    def update(self, bar: Bar) -> IndicatorRow:
        self._reset_daily(bar)
        close = float(bar.close)
        volume = float(bar.volume)
        tp = bar.typical_price

        self._cum_tpv += tp * volume
        self._cum_vol += volume
        vwap = self._cum_tpv / self._cum_vol if self._cum_vol > 0 else None

        self._prev_ema9 = self._ema9
        self._prev_ema20 = self._ema20
        self._ema9 = self._update_ema(self._ema9, close, 9)
        self._ema20 = self._update_ema(self._ema20, close, 20)
        self._ema200 = self._update_ema(self._ema200, close, 200)

        ema9_slope: Optional[float] = None
        ema20_slope: Optional[float] = None
        if self._prev_ema9 is not None and self._ema9 is not None:
            dt = 60.0
            if self._prev_bar_time is not None:
                try:
                    dt = max(1.0, (bar.open_time - self._prev_bar_time).total_seconds())
                except Exception:
                    pass
            ema9_slope = (self._ema9 - self._prev_ema9) / dt
        if self._prev_ema20 is not None and self._ema20 is not None:
            dt = 60.0
            if self._prev_bar_time is not None:
                try:
                    dt = max(1.0, (bar.open_time - self._prev_bar_time).total_seconds())
                except Exception:
                    pass
            ema20_slope = (self._ema20 - self._prev_ema20) / dt

        self._ema_fast = self._update_ema(self._ema_fast, close, self.macd_fast)
        self._ema_slow = self._update_ema(self._ema_slow, close, self.macd_slow)
        macd_line: Optional[float] = None
        macd_bullish: Optional[bool] = None
        if self._ema_fast is not None and self._ema_slow is not None:
            macd_line = self._ema_fast - self._ema_slow
            self._macd_signal = self._update_ema(self._macd_signal, macd_line, self.macd_signal)
            if self._macd_signal is not None:
                macd_bullish = macd_line > self._macd_signal

        self._volume_window.append(volume)
        vol_ma = sum(self._volume_window) / len(self._volume_window) if self._volume_window else None

        self._prev_bar_time = bar.open_time
        row = IndicatorRow(
            price=close,
            volume=volume,
            bar_time=bar.open_time,
            VWAP=vwap,
            EMA_9=self._ema9,
            EMA_20=self._ema20,
            EMA_200=self._ema200,
            EMA_9_slope=ema9_slope,
            EMA_20_slope=ema20_slope,
            MACD=macd_line,
            MACD_Signal=self._macd_signal,
            MACD_bullish=macd_bullish,
            VOL_MA_20=vol_ma,
        )
        self.last_row = row
        return row
