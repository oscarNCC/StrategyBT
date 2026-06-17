from __future__ import annotations

import unittest

from StrategyBT.config.config_schema import config_field_metadata


class ConfigSchemaTests(unittest.TestCase):
    def test_ema_slope_threshold_step_allows_decimals(self) -> None:
        meta = config_field_metadata()["micro"]["rules"]["EMA_Slope"]["threshold"]
        self.assertEqual(meta["type"], "float")
        self.assertEqual(meta["step"], 0.001)
        self.assertEqual(meta["min"], 0)
        self.assertIn("$/s", meta["label"])


if __name__ == "__main__":
    unittest.main()
