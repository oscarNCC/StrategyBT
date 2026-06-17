from __future__ import annotations

import unittest

from StrategyBT.downloader.fetch import et_range_to_utc_iso


class FetchTimezoneTests(unittest.TestCase):
    def test_et_winter_converts_to_utc(self) -> None:
        start, end = et_range_to_utc_iso("2026-02-05", "06:00", "10:00")
        self.assertEqual(start, "2026-02-05T11:00:00")
        self.assertEqual(end, "2026-02-05T15:00:00")

    def test_et_summer_converts_to_utc(self) -> None:
        start, end = et_range_to_utc_iso("2026-06-09", "06:00", "10:00")
        self.assertEqual(start, "2026-06-09T10:00:00")
        self.assertEqual(end, "2026-06-09T14:00:00")


if __name__ == "__main__":
    unittest.main()
