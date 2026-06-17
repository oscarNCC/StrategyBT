from __future__ import annotations

from collections import deque
from enum import Enum
from typing import TYPE_CHECKING, Deque, Literal, Optional

from StrategyBT.config.macro_config import (
    BullFlagConfig,
    BullFlagEntryMode,
    BullFlagEntryPriority,
)
from StrategyBT.data.types import Bar, Tick
from StrategyBT.macro.types import MacroState

if TYPE_CHECKING:
    from StrategyBT.micro.indicators import IndicatorRow

EntryKind = Literal["pullback", "breakout", "pullback_complete"]


class _InternalState(str, Enum):
    IDLE = "IDLE"
    IMPULSE = "IMPULSE"
    PULLBACK = "PULLBACK"


class BullFlagDetector:
    """
    Momentum pullback detector (default PULLBACK_COMPLETE):

    - Up: 1-3 green bars, rise >= impulse_min_pct from impulse_low to impulse_high
    - Pullback: 2-3 bars, retrace <= fib cap
    - Entry: bar 2 or 3 close when structure + optional filters pass

    Legacy modes PULLBACK / BREAKOUT / BOTH use prev-high / zone-break triggers.
    """

    def __init__(self, config: Optional[BullFlagConfig] = None) -> None:
        self.cfg = config or BullFlagConfig()
        self._state = _InternalState.IDLE
        self._bars: Deque[Bar] = deque(maxlen=self.cfg.volume_avg_window + 20)
        self._impulse_start: Optional[float] = None
        self._impulse_high: Optional[float] = None
        self._impulse_low: Optional[float] = None
        self._impulse_bars_used: int = 0
        self._pullback_count: int = 0
        self._pullback_low: Optional[float] = None
        self._pullback_high: Optional[float] = None
        self._pullback_zone_high: Optional[float] = None
        self._impulse_avg_vol: Optional[float] = None
        self._support_touched: bool = False
        self._active_bars: int = 0
        self._trigger_price: Optional[float] = None
        self._entry_kind: Optional[EntryKind] = None
        self._invalidated: bool = False
        self._entry_confirmed: bool = False
        self._entry_consumed: bool = False

    @property
    def macro_state(self) -> MacroState:
        if self._state == _InternalState.IDLE or self._invalidated:
            return MacroState.IDLE
        return MacroState.PULLBACK

    @property
    def trigger_price(self) -> Optional[float]:
        return self._trigger_price

    @property
    def entry_kind(self) -> Optional[EntryKind]:
        return self._entry_kind

    @property
    def entry_signal_active(self) -> bool:
        return self._entry_confirmed and not self._entry_consumed

    @property
    def is_forming(self) -> bool:
        return self._state in (_InternalState.IMPULSE, _InternalState.PULLBACK)

    def consume_entry_signal(self) -> None:
        self._entry_consumed = True

    def invalidate(self, reason: str = "") -> None:
        self._reset()
        self._invalidated = True

    def _reset(self) -> None:
        self._state = _InternalState.IDLE
        self._impulse_start = None
        self._impulse_high = None
        self._impulse_low = None
        self._impulse_bars_used = 0
        self._pullback_count = 0
        self._pullback_low = None
        self._pullback_high = None
        self._pullback_zone_high = None
        self._impulse_avg_vol = None
        self._support_touched = False
        self._active_bars = 0
        self._trigger_price = None
        self._entry_kind = None
        self._entry_confirmed = False
        self._entry_consumed = False

    def _is_momentum_mode(self) -> bool:
        return self.cfg.entry_mode == BullFlagEntryMode.PULLBACK_COMPLETE

    @staticmethod
    def _body(bar: Bar) -> float:
        return abs(float(bar.close) - float(bar.open))

    @staticmethod
    def _range(bar: Bar) -> float:
        return max(1e-12, float(bar.high) - float(bar.low))

    @staticmethod
    def _is_green(bar: Bar) -> bool:
        return float(bar.close) > float(bar.open)

    @staticmethod
    def _pct_move(a: float, b: float) -> float:
        if abs(a) < 1e-12:
            return 0.0
        return (float(b) - a) / a

    @staticmethod
    def _is_decreasing_volumes(vols: list[float], tolerance: float) -> bool:
        if len(vols) < 2:
            return True
        tol = max(0.0, float(tolerance))
        for prev, nxt in zip(vols, vols[1:]):
            if float(nxt) > float(prev) * (1.0 + tol):
                return False
        return float(vols[-1]) < float(vols[0])

    def _detect_impulse_window(self) -> Optional[tuple[float, float, float, int]]:
        k_max = min(3, int(self.cfg.impulse_max_bars))
        if len(self._bars) < 1:
            return None
        recent = list(self._bars)

        for k in range(1, k_max + 1):
            if len(self._bars) < k:
                continue
            window = recent[-k:]
            if self.cfg.require_all_green_in_impulse and not all(self._is_green(b) for b in window):
                continue
            impulse_low = min(float(b.low) for b in window)
            impulse_high = max(float(b.high) for b in window)
            if self._pct_move(impulse_low, impulse_high) < float(self.cfg.impulse_min_pct):
                continue
            if self.cfg.use_volume_filter:
                impulse_avg_vol = sum(float(b.volume) for b in window) / len(window)
                if impulse_avg_vol < self.cfg.impulse_min_avg_volume_abs:
                    continue
            return impulse_low, impulse_high, impulse_low, k
        return None

    def _pullback_retrace_frac(self, pullback_low: float) -> Optional[float]:
        if self._impulse_low is None or self._impulse_high is None:
            return None
        impulse_range = float(self._impulse_high) - float(self._impulse_low)
        if impulse_range <= 1e-12:
            return None
        return (float(self._impulse_high) - float(pullback_low)) / impulse_range

    def _check_invalidation(self, bar: Bar) -> bool:
        if not self.cfg.invalidate_below_impulse_low:
            return False
        if self._impulse_low is not None and float(bar.close) < float(self._impulse_low):
            return True
        return False

    def _bar_near_support(self, bar: Bar, row: Optional[IndicatorRow]) -> bool:
        if row is None:
            return False
        tol = float(self.cfg.support_tolerance_pct)
        low = float(bar.low)
        if row.EMA_9 is not None and row.EMA_9 > 0:
            if abs(low - float(row.EMA_9)) / float(row.EMA_9) <= tol:
                return True
        if row.VWAP is not None and row.VWAP > 0:
            if abs(low - float(row.VWAP)) / float(row.VWAP) <= tol:
                return True
        return False

    def _volume_contraction_ok(self) -> bool:
        if not self.cfg.require_volume_contraction:
            return True
        pullback_bars = list(self._bars)[-self._pullback_count :]
        if not pullback_bars or self._impulse_avg_vol is None or self._impulse_avg_vol <= 0:
            return False
        pullback_avg = sum(float(b.volume) for b in pullback_bars) / len(pullback_bars)
        threshold = float(self._impulse_avg_vol) * (1.0 - float(self.cfg.volume_contraction_pct))
        return pullback_avg < threshold

    def _legacy_pullback_volume_ok(self) -> bool:
        if not self.cfg.use_volume_filter:
            return True
        pullback_bars = list(self._bars)[-self._pullback_count :]
        impulse_bars = (
            list(self._bars)[-self._impulse_bars_used - self._pullback_count : -self._pullback_count]
            if len(self._bars) >= self._impulse_bars_used + self._pullback_count
            else []
        )
        if not pullback_bars or not impulse_bars:
            return True
        pullback_vols = [float(b.volume) for b in pullback_bars]
        pullback_avg = sum(pullback_vols) / len(pullback_vols)
        impulse_avg = self._impulse_avg_vol or (
            sum(float(b.volume) for b in impulse_bars) / len(impulse_bars)
        )
        if self.cfg.pullback_require_decreasing_volume:
            if not self._is_decreasing_volumes(pullback_vols, self.cfg.pullback_decreasing_tolerance):
                return False
        if impulse_avg > 0 and pullback_avg >= impulse_avg:
            return False
        return True

    def _support_ok(self) -> bool:
        if not self.cfg.require_support_ema_or_vwap:
            return True
        return self._support_touched

    def _try_pullback_complete_entry(self, bar: Bar) -> bool:
        if self._entry_confirmed:
            return False
        if self._pullback_count < int(self.cfg.min_pullback_bars):
            return False
        if self._pullback_count > int(self.cfg.max_pullback_bars):
            return False

        if self._pullback_low is not None:
            retrace = self._pullback_retrace_frac(self._pullback_low)
            if retrace is not None and retrace > float(self.cfg.pullback_max_retrace_frac):
                return False

        if not self._support_ok():
            return False
        if not self._volume_contraction_ok():
            return False
        if not self._legacy_pullback_volume_ok():
            return False

        self._trigger_price = float(bar.close)
        self._entry_kind = "pullback_complete"
        self._entry_confirmed = True
        return True

    def _zone_high_before_bar(self) -> Optional[float]:
        if self._pullback_zone_high is not None:
            return float(self._pullback_zone_high)
        if self._pullback_high is not None:
            return float(self._pullback_high)
        return None

    def _prev_bar(self) -> Optional[Bar]:
        if len(self._bars) < 2:
            return None
        return list(self._bars)[-2]

    def _green_ok(self, bar: Bar) -> bool:
        return not self.cfg.require_green_trigger_candle or self._is_green(bar)

    def _mode_allows_legacy_pullback(self) -> bool:
        return self.cfg.entry_mode in (BullFlagEntryMode.PULLBACK, BullFlagEntryMode.BOTH)

    def _mode_allows_breakout(self) -> bool:
        return self.cfg.entry_mode in (BullFlagEntryMode.BREAKOUT, BullFlagEntryMode.BOTH)

    def _try_legacy_pullback_entry(self, bar: Bar) -> Optional[float]:
        if not self._mode_allows_legacy_pullback():
            return None
        if not self._green_ok(bar):
            return None
        prev = self._prev_bar()
        if prev is None:
            return None
        trigger = float(prev.high) + float(self.cfg.pullback_entry_offset)
        if float(bar.high) > trigger:
            return trigger
        return None

    def _try_flag_breakout_entry(self, bar: Bar, zone_high: Optional[float]) -> Optional[float]:
        if not self._mode_allows_breakout():
            return None
        if zone_high is None:
            return None
        if not self._green_ok(bar):
            return None
        trigger = float(zone_high) + float(self.cfg.flag_zone_offset)
        if float(bar.high) <= trigger:
            return None
        if self.cfg.require_close_above_zone and float(bar.close) <= trigger:
            return None
        return trigger

    def _confirm_legacy_entry(self, bar: Bar, zone_high: Optional[float]) -> bool:
        if self._entry_confirmed:
            return False
        pullback_trigger = self._try_legacy_pullback_entry(bar)
        breakout_trigger = self._try_flag_breakout_entry(bar, zone_high)

        if pullback_trigger is not None and breakout_trigger is not None:
            if self.cfg.entry_mode == BullFlagEntryMode.BOTH:
                if self.cfg.entry_priority == BullFlagEntryPriority.PULLBACK_FIRST:
                    self._trigger_price = pullback_trigger
                    self._entry_kind = "pullback"
                else:
                    self._trigger_price = breakout_trigger
                    self._entry_kind = "breakout"
                self._entry_confirmed = True
                return True
            return False

        if pullback_trigger is not None:
            self._trigger_price = pullback_trigger
            self._entry_kind = "pullback"
            self._entry_confirmed = True
            return True
        if breakout_trigger is not None:
            self._trigger_price = breakout_trigger
            self._entry_kind = "breakout"
            self._entry_confirmed = True
            return True
        return False

    def _enter_pullback(self, bar: Bar) -> None:
        self._state = _InternalState.PULLBACK
        self._pullback_count = 1
        self._pullback_low = float(bar.low)
        self._pullback_high = float(bar.high)
        self._pullback_zone_high = float(bar.high)
        self._support_touched = False
        self._entry_confirmed = False
        self._entry_kind = None

    def update(
        self,
        bar: Bar,
        tick: Optional[Tick] = None,
        indicators: Optional[IndicatorRow] = None,
    ) -> MacroState:
        if not self.cfg.enabled:
            return MacroState.IDLE

        self._invalidated = False
        if self._check_invalidation(bar):
            self.invalidate("below_impulse_low")
            return MacroState.IDLE

        self._bars.append(bar)
        if self._state != _InternalState.IDLE:
            self._active_bars += 1

        if self._state == _InternalState.IDLE:
            found = self._detect_impulse_window()
            if found is not None:
                impulse_low, impulse_high, _, bars_used = found
                self._state = _InternalState.IMPULSE
                self._impulse_start = impulse_low
                self._impulse_high = impulse_high
                self._impulse_low = impulse_low
                self._impulse_bars_used = bars_used
                impulse_bars = list(self._bars)[-bars_used:]
                if impulse_bars:
                    self._impulse_avg_vol = sum(float(b.volume) for b in impulse_bars) / len(impulse_bars)
            return self.macro_state

        if self._state == _InternalState.IMPULSE:
            if self._impulse_bars_used >= int(self.cfg.impulse_max_bars):
                self._enter_pullback(bar)
                return self.macro_state

            if self._is_green(bar):
                new_high = max(float(bar.high), float(self._impulse_high or bar.high))
                new_low = min(float(bar.low), float(self._impulse_low or bar.low))
                if self._pct_move(new_low, new_high) >= float(self.cfg.impulse_min_pct):
                    self._impulse_high = new_high
                    self._impulse_low = new_low
                    self._impulse_bars_used += 1
                    return self.macro_state

            small_body = self._body(bar) <= self._range(bar) * self.cfg.pullback_small_body_max_pct_of_range
            no_new_high = float(bar.high) < float(self._impulse_high) if self._impulse_high else True
            if (not self._is_green(bar)) or small_body or no_new_high:
                self._enter_pullback(bar)
            return self.macro_state

        if self._state == _InternalState.PULLBACK:
            if indicators is not None and self._bar_near_support(bar, indicators):
                self._support_touched = True

            zone_high_before = self._zone_high_before_bar()

            self._pullback_count += 1
            self._pullback_low = min(float(bar.low), float(self._pullback_low or bar.low))
            self._pullback_high = max(float(bar.high), float(self._pullback_high or bar.high))
            self._pullback_zone_high = max(
                float(self._pullback_zone_high or bar.high),
                float(self._pullback_high),
            )

            if self._pullback_count > int(self.cfg.max_pullback_bars):
                self._reset()
                return MacroState.IDLE

            if self._pullback_low is not None:
                retrace = self._pullback_retrace_frac(self._pullback_low)
                if retrace is not None and retrace > float(self.cfg.pullback_max_retrace_frac):
                    self._reset()
                    return MacroState.IDLE

            if self._is_momentum_mode():
                if self._try_pullback_complete_entry(bar):
                    return self.macro_state
            elif self._confirm_legacy_entry(bar, zone_high_before):
                    return self.macro_state

            if self.entry_signal_active:
                return self.macro_state

            if not self._legacy_pullback_volume_ok():
                self._reset()
                return MacroState.IDLE

            if (
                self._is_momentum_mode()
                and self._pullback_count >= int(self.cfg.max_pullback_bars)
                and not self._entry_confirmed
            ):
                self._reset()

            return self.macro_state

        return self.macro_state


PullbackDetector = BullFlagDetector
