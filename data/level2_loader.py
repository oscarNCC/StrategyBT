from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd

from StrategyBT.api.schemas import Level2Snapshot


class Level2Loader:
    """Locate and query Level 2 MBP CSV files under data/Layer1/Level2."""

    def __init__(self, l2_dir: Path) -> None:
        self.l2_dir = l2_dir

    def find_l2_file(
        self,
        symbol: str,
        date: str,
        start: str = "06:00",
        end: str = "10:00",
        tz_name: str = "America/New_York",
    ) -> Optional[Path]:
        safe_symbol = symbol.upper()
        safe_tz = tz_name.replace("/", "_")
        start_s = start.replace(":", "")
        end_s = end.replace(":", "")
        exact = self.l2_dir / f"{safe_symbol}_{date}_{safe_tz}_{start_s}-{end_s}_l2.csv"
        if exact.exists():
            return exact
        if not self.l2_dir.exists():
            return None
        candidates = list(self.l2_dir.glob(f"{safe_symbol}_{date}_{safe_tz}_*_l2.csv"))
        return candidates[0] if candidates else None

    def load_snapshots(
        self,
        l2_csv: Path,
        start_unix: Optional[int] = None,
        end_unix: Optional[int] = None,
    ) -> pd.DataFrame:
        """Load L2 rows, optionally filtered to [start_unix, end_unix]."""
        if not l2_csv.exists():
            return pd.DataFrame()
        df = pd.read_csv(l2_csv)
        if "ts_event" not in df.columns:
            return pd.DataFrame()
        if start_unix is not None:
            df = df[df["ts_event"] >= start_unix]
        if end_unix is not None:
            df = df[df["ts_event"] <= end_unix]
        return df.reset_index(drop=True)

    def snapshot_at(
        self,
        df: pd.DataFrame,
        target_unix: int,
        tolerance_sec: int = 2,
    ) -> Optional[Level2Snapshot]:
        """Return the book snapshot closest to target_unix within tolerance."""
        if df.empty:
            return None
        diffs = (df["ts_event"] - target_unix).abs()
        idx = diffs.idxmin()
        best_diff = int(diffs.loc[idx])
        if best_diff > tolerance_sec:
            return None
        row = df.loc[idx]
        bids: list[list[float]] = []
        asks: list[list[float]] = []
        for lvl in range(10):
            px_col = f"bid_px_{lvl}"
            sz_col = f"bid_sz_{lvl}"
            if px_col in df.columns and sz_col in df.columns:
                px = float(row[px_col])
                sz = float(row[sz_col])
                if px > 0 and sz > 0:
                    bids.append([px, sz])
            px_col = f"ask_px_{lvl}"
            sz_col = f"ask_sz_{lvl}"
            if px_col in df.columns and sz_col in df.columns:
                px = float(row[px_col])
                sz = float(row[sz_col])
                if px > 0 and sz > 0:
                    asks.append([px, sz])
        return Level2Snapshot(timestamp=int(row["ts_event"]), bids=bids, asks=asks)

    @staticmethod
    def to_unix(dt: datetime) -> int:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp())
