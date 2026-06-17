import unittest
from datetime import datetime

from StrategyBT.config.macro_config import BreakoutConfig
from StrategyBT.data.types import Bar
from StrategyBT.macro.breakout import BreakoutDetector
from StrategyBT.macro.types import MacroState


def _bar(h: float, minute: int, o: float | None = None, l: float | None = None, c: float | None = None) -> Bar:
    ts = datetime(2025, 9, 23, 8, minute, 0)
    o = o if o is not None else h - 0.05
    l = l if l is not None else h - 0.10
    c = c if c is not None else h - 0.02
    return Bar(open_time=ts, open=o, high=h, low=l, close=c, volume=50_000.0, last_ts=ts)


class TestBreakoutDetector(unittest.TestCase):
    def test_unconsumed_entry_expires_next_bar(self):
        """Breakout entry must not stay active across many bars without a fill."""
        cfg = BreakoutConfig(min_breakout_pct=0.001, cooldown_bars=2)
        det = BreakoutDetector(cfg)
        det.update(_bar(5.0, 0))
        det.update(_bar(5.002, 1))
        det.update(_bar(5.01, 2))
        self.assertEqual(det.macro_state, MacroState.BREAKOUT)
        self.assertTrue(det.entry_signal_active)
        det.update(_bar(5.22, 3))
        self.assertFalse(det.entry_signal_active)
        self.assertIsNone(det.trigger_price)


if __name__ == "__main__":
    unittest.main()
