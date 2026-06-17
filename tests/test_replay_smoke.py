import unittest
from pathlib import Path

from StrategyBT.config.backtest_config import build_config
from StrategyBT.data.tick_loader import TickDataLoader
from StrategyBT.engine.replay import TickReplayEngine


class TestReplaySmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.root = Path(__file__).resolve().parents[1]
        cls.ticks_dir = cls.root / "data" / "Layer1" / "Ticks"
        cls.loader = TickDataLoader(cls.ticks_dir, project_root=cls.root)

    def test_bcda_smoke(self):
        path = self.loader.find_tick_file("BCDA", "2025-09-18", "07:30", "10:00")
        if path is None or not path.exists():
            self.skipTest("BCDA 2025-09-18 tick file not available")
        cfg = build_config()
        engine = TickReplayEngine(cfg)
        result = engine.run("BCDA", "2025-09-18", path)
        self.assertGreater(result.ticks_processed, 0)
        self.assertIsInstance(result.final_equity, float)


if __name__ == "__main__":
    unittest.main()
