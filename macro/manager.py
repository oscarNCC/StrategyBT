from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from StrategyBT.config.macro_config import MacroConfig, MacroPriority
from StrategyBT.data.types import Bar, Tick
from StrategyBT.macro.breakout import BreakoutDetector
from StrategyBT.macro.bull_flag import BullFlagDetector
from StrategyBT.macro.types import MacroState

if TYPE_CHECKING:
    from StrategyBT.micro.indicators import IndicatorRow


@dataclass
class MacroUpdateResult:
    state: MacroState
    trigger_price: Optional[float] = None
    reason: str = ""


class MacroPatternManager:
    """Unified macro regime manager (Bull-Flag / HOD Breakout)."""

    def __init__(self, config: Optional[MacroConfig] = None) -> None:
        self.config = config or MacroConfig()
        self.bull_flag = BullFlagDetector(self.config.bull_flag)
        self.hod_breakout = BreakoutDetector(self.config.hod_breakout)
        self.current_state = MacroState.IDLE
        self._active_bars = 0
        self._last_trigger: Optional[float] = None

    @property
    def pullback(self) -> BullFlagDetector:
        """Backward-compatible alias."""
        return self.bull_flag

    @property
    def breakout(self) -> BreakoutDetector:
        """Backward-compatible alias for HOD breakout."""
        return self.hod_breakout

    def is_active(self) -> bool:
        return self.current_state != MacroState.IDLE

    def is_entry_ready(self) -> bool:
        if self.current_state == MacroState.PULLBACK:
            return self.bull_flag.entry_signal_active
        if self.current_state == MacroState.BREAKOUT:
            return self.hod_breakout.entry_signal_active
        return False

    def consume_entry_signal(self) -> None:
        if self.current_state == MacroState.PULLBACK:
            self.bull_flag.consume_entry_signal()
        elif self.current_state == MacroState.BREAKOUT:
            self.hod_breakout.consume_entry_signal()

    def invalidate(self, reason: str = "") -> None:
        self.bull_flag.invalidate(reason)
        self.hod_breakout.invalidate(reason)
        self.current_state = MacroState.IDLE
        self._active_bars = 0
        self._last_trigger = None

    @property
    def trigger_price(self) -> Optional[float]:
        return self._last_trigger

    def update(
        self,
        bar: Bar,
        tick: Optional[Tick] = None,
        indicators: Optional[IndicatorRow] = None,
    ) -> MacroState:
        if self.is_active():
            self._active_bars += 1
            if self._active_bars > self.config.max_active_bars:
                self.invalidate("timeout")
                return MacroState.IDLE

        bf_state = MacroState.IDLE
        hod_state = MacroState.IDLE

        if self.config.bull_flag.enabled:
            bf_state = self.bull_flag.update(bar, tick, indicators=indicators)
        if self.config.enabled_hod_breakout:
            hod_state = self.hod_breakout.update(bar, tick)

        if self.bull_flag.is_forming:
            self.hod_breakout.expire_entry_signal()

        priority = self.config.priority
        bull_first = priority in (MacroPriority.BULL_FLAG_FIRST, MacroPriority.PULLBACK_FIRST)

        if bull_first:
            if bf_state == MacroState.PULLBACK or self.bull_flag.is_forming:
                self.current_state = MacroState.PULLBACK
                self._last_trigger = self.bull_flag.trigger_price
                self._active_bars = max(1, self._active_bars)
                return self.current_state
            if hod_state == MacroState.BREAKOUT:
                self.current_state = MacroState.BREAKOUT
                self._last_trigger = self.hod_breakout.trigger_price
                self._active_bars = max(1, self._active_bars)
                return self.current_state
        else:
            if hod_state == MacroState.BREAKOUT:
                self.current_state = MacroState.BREAKOUT
                self._last_trigger = self.hod_breakout.trigger_price
                self._active_bars = max(1, self._active_bars)
                return self.current_state
            if bf_state == MacroState.PULLBACK or self.bull_flag.is_forming:
                self.current_state = MacroState.PULLBACK
                self._last_trigger = self.bull_flag.trigger_price
                self._active_bars = max(1, self._active_bars)
                return self.current_state

        self.current_state = MacroState.IDLE
        self._last_trigger = None
        self._active_bars = 0
        return self.current_state
