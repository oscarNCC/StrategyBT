from __future__ import annotations

from enum import Enum


class MacroState(str, Enum):
    IDLE = "IDLE"
    PULLBACK = "PULLBACK"
    BREAKOUT = "BREAKOUT"
