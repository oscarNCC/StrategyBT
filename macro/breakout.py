from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from StrategyBT.config.macro_config import BreakoutConfig
from StrategyBT.data.types import Bar, Tick
from StrategyBT.macro.types import MacroState


class BreakoutDetector:
    """HOD breakout detector mapped to MacroState.BREAKOUT."""

    def __init__(self, config: Optional[BreakoutConfig] = None) -> None:
        self.cfg = config or BreakoutConfig()
        self._current_date: Optional[date] = None
        self._hod: Optional[float] = None
        self._armed: bool = False
        self._breakout_level: Optional[float] = None
        self._fired: bool = False
        self._cooldown: int = 0
        self._volume_history: list[float] = []
        self._active: bool = False
        self._trigger_price: Optional[float] = None
        self._entry_consumed: bool = False

    @property
    def macro_state(self) -> MacroState:
        return MacroState.BREAKOUT if self._active else MacroState.IDLE

    @property
    def trigger_price(self) -> Optional[float]:
        return self._trigger_price

    @property
    def entry_signal_active(self) -> bool:
        return self._active and self._trigger_price is not None and not self._entry_consumed

    def consume_entry_signal(self) -> None:
        self._entry_consumed = True

    def expire_entry_signal(self) -> None:
        """Drop an unconsumed breakout entry (stale signal)."""
        if self._entry_consumed:
            return
        self._active = False
        self._trigger_price = None

    def invalidate(self, reason: str = "") -> None:
        self._active = False
        self._armed = False
        self._breakout_level = None
        self._trigger_price = None
        self._entry_consumed = False

    def _reset_for_new_day(self, bar: Bar) -> None:
        bar_date = bar.open_time.date()
        if self._current_date != bar_date:
            self._current_date = bar_date
            self._hod = float(bar.high)
            self._armed = False
            self._breakout_level = None
            self._fired = False
            self._cooldown = 0
            self._volume_history = []
            self._active = False
            self._trigger_price = None
            self._entry_consumed = False

    def _update_hod(self, high: float, timestamp: datetime) -> None:
        if self._hod is None:
            self._hod = float(high)
            return
        if float(high) > self._hod:
            old_hod = self._hod
            self._hod = float(high)
            if self.cfg.min_breakout_pct > 0:
                self._breakout_level = old_hod * (1.0 + float(self.cfg.min_breakout_pct))
            else:
                self._breakout_level = old_hod
            self._armed = True

    def _check_volume_confirmation(self, bar: Bar) -> bool:
        if not self.cfg.require_volume_confirmation:
            return True
        if len(self._volume_history) < self.cfg.volume_lookback_bars:
            return True
        avg_volume = sum(self._volume_history) / len(self._volume_history)
        if avg_volume <= 0:
            return True
        return float(bar.volume) >= avg_volume * float(self.cfg.volume_multiplier)

    def update(self, bar: Bar, tick: Optional[Tick] = None) -> MacroState:
        self._reset_for_new_day(bar)
        self._volume_history.append(float(bar.volume))
        if len(self._volume_history) > self.cfg.volume_lookback_bars:
            self._volume_history.pop(0)

        if self._active and self.cfg.invalidate_below_breakout and self._breakout_level is not None:
            if float(bar.close) < float(self._breakout_level):
                self.invalidate("below_breakout")
                return MacroState.IDLE

        if self._cooldown > 0:
            self._cooldown -= 1
            if self._cooldown <= 0:
                self._armed = False
                self._breakout_level = None
                self._active = False
            return self.macro_state

        if self._fired:
            if not self._entry_consumed:
                self.expire_entry_signal()
            self._cooldown = max(0, int(self.cfg.cooldown_bars))
            self._armed = False
            self._fired = False
            return self.macro_state

        self._update_hod(bar.high, bar.last_ts)

        breakout = self._breakout_level
        if self._armed and breakout is not None:
            if float(bar.high) >= float(breakout):
                if self._check_volume_confirmation(bar):
                    self._fired = True
                    self._active = True
                    self._trigger_price = float(breakout)
                    self._armed = False
                    return MacroState.BREAKOUT

        if tick and self.cfg.allow_intrabar_entry and self._armed and self._breakout_level is not None:
            if float(bar.high) >= float(self._breakout_level):
                self._fired = True
                self._active = True
                self._trigger_price = float(self._breakout_level)
                self._armed = False
                return MacroState.BREAKOUT

        return self.macro_state
