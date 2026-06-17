from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from StrategyBT.data.tick_loader import TickDataLoader
from StrategyBT.downloader.config import DownloadConfig
from StrategyBT.downloader.transform import transform_trades_df
from StrategyBT.downloader.writer import tick_output_path, write_tick_csv


class DownloadTransformTests(unittest.TestCase):
    def test_transform_nanosecond_price_and_timestamp(self) -> None:
        raw = pd.DataFrame(
            {
                "ts_event": [1_758_195_004_000_000_000, 1_758_195_016_000_000_000],
                "price": [1_380_000_000, 1_370_000_000],
                "size": [607, 38],
            }
        )
        out = transform_trades_df(raw)
        self.assertEqual(list(out.columns), ["ts_event", "price", "size"])
        self.assertEqual(out["ts_event"].tolist(), [1_758_195_004, 1_758_195_016])
        self.assertAlmostEqual(out["price"].iloc[0], 1.38)
        self.assertAlmostEqual(out["price"].iloc[1], 1.37)
        self.assertEqual(out["size"].tolist(), [607, 38])

    def test_transform_empty_returns_columns(self) -> None:
        out = transform_trades_df(pd.DataFrame())
        self.assertEqual(list(out.columns), ["ts_event", "price", "size"])
        self.assertTrue(out.empty)

    def test_writer_path_matches_tick_loader(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ticks_dir = Path(tmp)
            cfg = DownloadConfig(ticks_dir=ticks_dir)
            out_path = tick_output_path(cfg, "BNAI", "2026-02-05")
            loader = TickDataLoader(ticks_dir)
            expected = loader.get_tick_file_path("BNAI", "2026-02-05", start="06:00", end="10:00")
            self.assertEqual(out_path, expected)
            self.assertEqual(out_path.name, "BNAI_2026-02-05_America_New_York_0600-1000_ticks.csv")

    def test_write_and_find_tick_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ticks_dir = Path(tmp)
            cfg = DownloadConfig(ticks_dir=ticks_dir, skip_existing=True)
            df = pd.DataFrame(
                {
                    "ts_event": [1_758_195_004],
                    "price": [1.38],
                    "size": [607],
                }
            )
            written = write_tick_csv(cfg, "BNAI", "2026-02-05", df)
            self.assertIsNotNone(written)
            assert written is not None

            loader = TickDataLoader(ticks_dir)
            found = loader.find_tick_file("BNAI", "2026-02-05", "06:00", "10:00")
            self.assertEqual(found, written)

            skipped = write_tick_csv(cfg, "BNAI", "2026-02-05", df)
            self.assertIsNone(skipped)


if __name__ == "__main__":
    unittest.main()
