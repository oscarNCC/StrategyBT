from __future__ import annotations

import pandas as pd

from StrategyBT.downloader.fetch_l2 import transform_l2_df
from StrategyBT.data.level2_loader import Level2Loader, Level2Snapshot  # noqa: F401


def _sample_mbp_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts_event": [1772017600, 1772017610],
            "bid_px_00": [3_820_000_000, 3_830_000_000],
            "bid_sz_00": [100, 120],
            "bid_px_01": [3_810_000_000, 3_820_000_000],
            "bid_sz_01": [200, 250],
            "ask_px_00": [3_830_000_000, 3_840_000_000],
            "ask_sz_00": [80, 90],
            "ask_px_01": [3_840_000_000, 3_850_000_000],
            "ask_sz_01": [150, 160],
        }
    )


def test_transform_l2_scales_prices_and_levels_columns() -> None:
    out = transform_l2_df(_sample_mbp_df(), levels=10)
    assert "ts_event" in out.columns
    assert "bid_px_0" in out.columns
    assert "ask_sz_1" in out.columns
    # Prices scaled down from 1e9 fixed-point
    assert out.loc[0, "bid_px_0"] == 3.82
    assert out.loc[1, "ask_px_1"] == 3.85
    # Sizes preserved
    assert out.loc[0, "bid_sz_0"] == 100


def test_transform_l2_empty_df_has_full_columns() -> None:
    out = transform_l2_df(pd.DataFrame(), levels=10)
    assert "ts_event" in out.columns
    # All 10 levels present on both sides
    for side in ("bid", "ask"):
        for lvl in range(10):
            assert f"{side}_px_{lvl}" in out.columns
            assert f"{side}_sz_{lvl}" in out.columns


def test_snapshot_at_picks_closest_within_tolerance() -> None:
    loader = Level2Loader(__import__("pathlib").Path("/tmp/__nonexistent__"))
    df = transform_l2_df(_sample_mbp_df(), levels=10)
    snap = loader.snapshot_at(df, target_unix=1772017601, tolerance_sec=2)
    assert snap is not None
    assert snap.timestamp == 1772017600
    assert snap.bids[0] == [3.82, 100.0]
    assert snap.asks[1] == [3.84, 150.0]


def test_snapshot_at_returns_none_outside_tolerance() -> None:
    loader = Level2Loader(__import__("pathlib").Path("/tmp/__nonexistent__"))
    df = transform_l2_df(_sample_mbp_df(), levels=10)
    snap = loader.snapshot_at(df, target_unix=1772017900, tolerance_sec=2)
    assert snap is None


def test_snapshot_at_drops_empty_levels() -> None:
    loader = Level2Loader(__import__("pathlib").Path("/tmp/__nonexistent__"))
    df = transform_l2_df(_sample_mbp_df(), levels=10)
    snap = loader.snapshot_at(df, target_unix=1772017600, tolerance_sec=2)
    assert snap is not None
    # Only levels 0 and 1 are populated in the source -> 2 entries each side
    assert len(snap.bids) == 2
    assert len(snap.asks) == 2
