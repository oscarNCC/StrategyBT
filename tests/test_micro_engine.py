import unittest
from datetime import datetime

from StrategyBT.config.defaults import default_micro_rules
from StrategyBT.micro.engine import MicroEngine, MicroRule
from StrategyBT.micro.indicators import IndicatorRow
from StrategyBT.micro.operators import Operator


class TestMicroEngine(unittest.TestCase):
    def test_all_passed_when_no_rules_enabled(self):
        engine = MicroEngine(default_micro_rules())
        row = IndicatorRow(
            price=10.0,
            volume=1000.0,
            bar_time=datetime.now(),
            VWAP=10.01,
            EMA_9_slope=0.05,
            MACD_bullish=True,
            VOL_MA_20=500.0,
        )
        result = engine.evaluate(row)
        self.assertEqual(result.conditions, {})
        self.assertTrue(result.all_passed)

    def test_macd_fail(self):
        rules = {"MACD": MicroRule(kind="bool", target="MACD_bullish", expected=True)}
        engine = MicroEngine(rules)
        row = IndicatorRow(
            price=10.0,
            volume=100.0,
            bar_time=datetime.now(),
            MACD_bullish=False,
        )
        result = engine.evaluate(row)
        self.assertFalse(result.all_passed)

    def test_ema_slope_compare(self):
        rules = {
            "EMA_Slope": MicroRule(
                kind="compare",
                target="EMA_9_slope",
                operator=Operator.GREATER,
                threshold=0.0,
            )
        }
        engine = MicroEngine(rules)
        row = IndicatorRow(price=1.0, volume=1.0, bar_time=datetime.now(), EMA_9_slope=-0.1)
        self.assertFalse(engine.evaluate(row).all_passed)


if __name__ == "__main__":
    unittest.main()
