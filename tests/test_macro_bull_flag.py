import unittest
from datetime import datetime

from StrategyBT.config.macro_config import BullFlagConfig, BullFlagEntryMode, BullFlagEntryPriority
from StrategyBT.data.types import Bar
from StrategyBT.macro.bull_flag import BullFlagDetector
from StrategyBT.macro.types import MacroState
from StrategyBT.micro.indicators import IndicatorRow


def _bar(o, h, l, c, v=50_000.0, minute=0) -> Bar:
    ts = datetime(2025, 9, 18, 8, minute, 0)
    return Bar(open_time=ts, open=o, high=h, low=l, close=c, volume=v, last_ts=ts)


def _row(ema9=None, vwap=None) -> IndicatorRow:
    return IndicatorRow(
        price=1.0,
        volume=50_000.0,
        bar_time=datetime(2025, 9, 18, 8, 0, 0),
        EMA_9=ema9,
        VWAP=vwap,
    )


def _run_impulse_pullback(det: BullFlagDetector, impulse_vol=100_000.0):
    """One green impulse bar (>=5%) then first pullback bar."""
    det.update(_bar(1.0, 1.15, 0.99, 1.12, v=impulse_vol, minute=0))
    det.update(_bar(1.12, 1.13, 1.08, 1.09, v=30_000.0, minute=1))


class TestMomentumPullback(unittest.TestCase):
    def test_starts_idle(self):
        det = BullFlagDetector()
        self.assertEqual(det.macro_state, MacroState.IDLE)

    def test_up_phase_single_green_5pct_enters_pullback(self):
        det = BullFlagDetector()
        det.update(_bar(1.0, 1.06, 1.0, 1.05, minute=0))
        self.assertEqual(det.macro_state, MacroState.PULLBACK)
        det.update(_bar(1.05, 1.05, 1.02, 1.03, minute=1))
        self.assertEqual(det.macro_state, MacroState.PULLBACK)
        self.assertFalse(det.entry_signal_active)

    def test_no_entry_on_pullback_bar1(self):
        det = BullFlagDetector()
        _run_impulse_pullback(det)
        self.assertIsNone(det.trigger_price)
        self.assertFalse(det.entry_signal_active)

    def test_entry_on_pullback_bar2_when_all_core_met(self):
        det = BullFlagDetector()
        _run_impulse_pullback(det)
        det.update(_bar(1.09, 1.10, 1.07, 1.085, minute=2))
        self.assertTrue(det.entry_signal_active)
        self.assertAlmostEqual(det.trigger_price, 1.085, places=3)
        self.assertEqual(det.entry_kind, "pullback_complete")

    def test_entry_on_pullback_bar3_when_bar2_skipped(self):
        cfg = BullFlagConfig(require_support_ema_or_vwap=True, support_tolerance_pct=0.05)
        det = BullFlagDetector(cfg)
        _run_impulse_pullback(det)
        det.update(_bar(1.09, 1.10, 1.07, 1.08, minute=2), indicators=_row(ema9=1.20))
        self.assertFalse(det.entry_signal_active)
        det.update(_bar(1.08, 1.09, 1.06, 1.07, minute=3), indicators=_row(ema9=1.06))
        self.assertTrue(det.entry_signal_active)
        self.assertAlmostEqual(det.trigger_price, 1.07, places=3)

    def test_reset_after_pullback_bar4(self):
        cfg = BullFlagConfig(require_support_ema_or_vwap=True)
        det = BullFlagDetector(cfg)
        _run_impulse_pullback(det)
        for m, (o, h, l, c) in enumerate(
            [(1.09, 1.10, 1.05, 1.08), (1.08, 1.09, 1.04, 1.05), (1.05, 1.06, 1.03, 1.04)],
            start=2,
        ):
            det.update(_bar(o, h, l, c, minute=m), indicators=_row(ema9=2.0))
        self.assertEqual(det.macro_state, MacroState.IDLE)
        self.assertFalse(det.entry_signal_active)

    def test_fib_61_invalidates(self):
        det = BullFlagDetector()
        det.update(_bar(1.0, 1.15, 0.99, 1.12, minute=0))
        det.update(_bar(1.12, 1.13, 1.08, 1.09, minute=1))
        det.update(_bar(1.09, 1.10, 1.00, 1.02, minute=2))
        self.assertEqual(det.macro_state, MacroState.IDLE)

    def test_support_filter_when_enabled(self):
        cfg = BullFlagConfig(require_support_ema_or_vwap=True, support_tolerance_pct=0.03)
        det = BullFlagDetector(cfg)
        _run_impulse_pullback(det)
        det.update(_bar(1.09, 1.10, 1.07, 1.085, minute=2), indicators=_row(ema9=2.0))
        self.assertFalse(det.entry_signal_active)
        det.update(_bar(1.085, 1.09, 1.08, 1.08, minute=3), indicators=_row(ema9=1.08))
        self.assertTrue(det.entry_signal_active)

    def test_volume_contraction_when_enabled(self):
        cfg = BullFlagConfig(
            require_volume_contraction=True,
            volume_contraction_pct=0.30,
            min_pullback_bars=2,
            max_pullback_bars=3,
        )
        det = BullFlagDetector(cfg)
        det.update(_bar(1.0, 1.15, 0.99, 1.12, v=100_000.0, minute=0))
        det.update(_bar(1.12, 1.13, 1.08, 1.09, v=80_000.0, minute=1))
        det.update(_bar(1.09, 1.10, 1.07, 1.085, v=80_000.0, minute=2))
        self.assertFalse(det.entry_signal_active)

        det2 = BullFlagDetector(cfg)
        det2.update(_bar(1.0, 1.15, 0.99, 1.12, v=100_000.0, minute=0))
        det2.update(_bar(1.12, 1.13, 1.08, 1.09, v=50_000.0, minute=1))
        det2.update(_bar(1.09, 1.10, 1.07, 1.085, v=40_000.0, minute=2))
        self.assertTrue(det2.entry_signal_active)

    def test_invalidate_resets(self):
        det = BullFlagDetector()
        det.invalidate("test")
        self.assertEqual(det.macro_state, MacroState.IDLE)

    def test_entry_signal_consumed_once(self):
        det = BullFlagDetector()
        _run_impulse_pullback(det)
        det.update(_bar(1.09, 1.10, 1.07, 1.085, minute=2))
        self.assertTrue(det.entry_signal_active)
        det.consume_entry_signal()
        self.assertFalse(det.entry_signal_active)


class TestLegacyBullFlagModes(unittest.TestCase):
    def test_pullback_mode_prev_high_trigger(self):
        cfg = BullFlagConfig(
            entry_mode=BullFlagEntryMode.PULLBACK,
            impulse_min_pct=0.08,
            max_pullback_bars=4,
            use_volume_filter=False,
        )
        det = BullFlagDetector(cfg)
        det.update(_bar(1.0, 1.15, 0.99, 1.12, minute=0))
        det.update(_bar(1.12, 1.13, 1.08, 1.09, minute=1))
        self.assertIsNone(det.trigger_price)
        det.update(_bar(1.09, 1.14, 1.08, 1.12, minute=2))
        self.assertIsNotNone(det.trigger_price)
        self.assertAlmostEqual(det.trigger_price, 1.13, places=2)
        self.assertEqual(det.entry_kind, "pullback")
        self.assertTrue(det.entry_signal_active)

    def test_pullback_mode_ignores_zone_only_break(self):
        cfg = BullFlagConfig(
            entry_mode=BullFlagEntryMode.PULLBACK,
            impulse_min_pct=0.08,
            max_pullback_bars=4,
            use_volume_filter=False,
            require_green_trigger_candle=True,
        )
        det = BullFlagDetector(cfg)
        det.update(_bar(1.0, 1.15, 0.99, 1.12, minute=0))
        det.update(_bar(1.12, 1.13, 1.08, 1.09, minute=1))
        det.update(_bar(1.11, 1.16, 1.08, 1.07, minute=2))
        self.assertIsNone(det.trigger_price)

    def test_breakout_mode_flag_zone_trigger(self):
        cfg = BullFlagConfig(
            entry_mode=BullFlagEntryMode.BREAKOUT,
            impulse_min_pct=0.08,
            impulse_max_bars=3,
            max_pullback_bars=4,
            use_volume_filter=False,
            flag_zone_offset=0.01,
        )
        det = BullFlagDetector(cfg)
        det.update(_bar(1.0, 1.15, 0.99, 1.12, minute=0))
        det.update(_bar(1.12, 1.13, 1.08, 1.09, minute=1))
        det.update(_bar(1.09, 1.11, 1.07, 1.08, minute=2))
        self.assertIsNone(det.trigger_price)
        det.update(_bar(1.08, 1.15, 1.08, 1.14, minute=3))
        self.assertIsNotNone(det.trigger_price)
        self.assertAlmostEqual(det.trigger_price, 1.14, places=2)
        self.assertEqual(det.entry_kind, "breakout")

    def test_breakout_mode_prev_high_alone_does_not_trigger(self):
        cfg = BullFlagConfig(
            entry_mode=BullFlagEntryMode.BREAKOUT,
            impulse_min_pct=0.08,
            max_pullback_bars=4,
            use_volume_filter=False,
            flag_zone_offset=0.05,
        )
        det = BullFlagDetector(cfg)
        det.update(_bar(1.0, 1.15, 0.99, 1.12, minute=0))
        det.update(_bar(1.12, 1.13, 1.08, 1.09, minute=1))
        det.update(_bar(1.09, 1.14, 1.08, 1.12, minute=2))
        self.assertIsNone(det.trigger_price)

    def test_both_mode_pullback_priority(self):
        cfg = BullFlagConfig(
            entry_mode=BullFlagEntryMode.BOTH,
            entry_priority=BullFlagEntryPriority.PULLBACK_FIRST,
            impulse_min_pct=0.08,
            max_pullback_bars=4,
            use_volume_filter=False,
            flag_zone_offset=0.01,
        )
        det = BullFlagDetector(cfg)
        det.update(_bar(1.0, 1.15, 0.99, 1.12, minute=0))
        det.update(_bar(1.12, 1.13, 1.08, 1.09, minute=1))
        det.update(_bar(1.09, 1.15, 1.08, 1.14, minute=2))
        self.assertEqual(det.entry_kind, "pullback")
        self.assertAlmostEqual(det.trigger_price, 1.13, places=2)


if __name__ == "__main__":
    unittest.main()
