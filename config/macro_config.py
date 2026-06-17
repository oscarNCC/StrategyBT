from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class BullFlagEntryMode(str, Enum):
    PULLBACK_COMPLETE = "PULLBACK_COMPLETE"
    PULLBACK = "PULLBACK"
    BREAKOUT = "BREAKOUT"
    BOTH = "BOTH"


class BullFlagEntryPriority(str, Enum):
    PULLBACK_FIRST = "PULLBACK_FIRST"
    BREAKOUT_FIRST = "BREAKOUT_FIRST"


class MacroPriority(str, Enum):
    BULL_FLAG_FIRST = "BULL_FLAG_FIRST"
    HOD_BREAKOUT_FIRST = "HOD_BREAKOUT_FIRST"
    PULLBACK_FIRST = "BULL_FLAG_FIRST"
    BREAKOUT_FIRST = "HOD_BREAKOUT_FIRST"


@dataclass
class BullFlagConfig:
    enabled: bool = True
    entry_mode: BullFlagEntryMode = BullFlagEntryMode.PULLBACK_COMPLETE
    entry_priority: BullFlagEntryPriority = BullFlagEntryPriority.PULLBACK_FIRST

    # Up phase (1-3 green bars, >= impulse_min_pct rise)
    impulse_min_pct: float = 0.05
    impulse_max_bars: int = 3
    require_all_green_in_impulse: bool = True

    # Pullback phase (2-3 bars, fib retrace cap)
    min_pullback_bars: int = 2
    max_pullback_bars: int = 3
    pullback_max_retrace_frac: float = 0.618
    pullback_small_body_max_pct_of_range: float = 0.6

    # Optional filters (default off for debug)
    require_volume_contraction: bool = False
    volume_contraction_pct: float = 0.30
    require_support_ema_or_vwap: bool = False
    support_tolerance_pct: float = 0.03

    use_volume_filter: bool = False
    impulse_min_avg_volume_abs: float = 30_000.0
    pullback_require_decreasing_volume: bool = False
    pullback_decreasing_tolerance: float = 0.05
    volume_avg_window: int = 20
    allow_intrabar_entry: bool = False
    invalidate_below_impulse_low: bool = False

    # Legacy entry modes (PULLBACK / BREAKOUT / BOTH)
    require_green_trigger_candle: bool = False
    pullback_entry_offset: float = 0.0
    flag_zone_offset: float = 0.0
    require_close_above_zone: bool = False


PullbackConfig = BullFlagConfig


@dataclass
class BreakoutConfig:
    """HOD (high-of-day) breakout — separate from bull-flag flag-zone breakout."""

    min_breakout_pct: float = 0.001
    allow_intrabar_entry: bool = False
    cooldown_bars: int = 2
    require_volume_confirmation: bool = False
    volume_multiplier: float = 1.5
    volume_lookback_bars: int = 10
    invalidate_below_breakout: bool = True


@dataclass
class MacroConfig:
    bull_flag: BullFlagConfig = field(default_factory=BullFlagConfig)
    hod_breakout: BreakoutConfig = field(default_factory=BreakoutConfig)
    enabled_hod_breakout: bool = False
    priority: MacroPriority = MacroPriority.BULL_FLAG_FIRST
    max_active_bars: int = 30

    @property
    def enabled_pullback(self) -> bool:
        return self.bull_flag.enabled

    @enabled_pullback.setter
    def enabled_pullback(self, value: bool) -> None:
        self.bull_flag.enabled = value

    @property
    def enabled_breakout(self) -> bool:
        return self.enabled_hod_breakout

    @enabled_breakout.setter
    def enabled_breakout(self, value: bool) -> None:
        self.enabled_hod_breakout = value

    @property
    def pullback(self) -> BullFlagConfig:
        return self.bull_flag

    @property
    def breakout(self) -> BreakoutConfig:
        return self.hod_breakout
