from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from StrategyBT.config.paths import REPO_ROOT, TICKS_DIR

SYMBOLS_CSV = REPO_ROOT / "data" / "symbols.csv"
API_KEY_ENV = "DATABENTO_API_KEY"

# Databento schemas that carry full order-book depth (market by price).
L2_SCHEMAS = {"mbp-1", "mbp-10"}


@dataclass
class DownloadConfig:
    dataset: str = "XNAS.ITCH"
    schema: str = "trades"
    stype_in: str = "raw_symbol"
    start_time: str = "06:00"
    end_time: str = "10:00"
    tz_name: str = "America/New_York"
    ticks_dir: Path = TICKS_DIR
    l2_dir: Path = REPO_ROOT / "data" / "Layer1" / "Level2"
    symbols_csv: Path = SYMBOLS_CSV
    skip_existing: bool = True

    def api_key(self) -> str:
        key = os.environ.get(API_KEY_ENV, "").strip()
        if not key:
            raise RuntimeError(
                f"Missing Databento API key. Set the {API_KEY_ENV} environment variable."
            )
        return key

    @property
    def is_level2(self) -> bool:
        return self.schema in L2_SCHEMAS

    @property
    def levels(self) -> int:
        if self.schema == "mbp-10":
            return 10
        if self.schema == "mbp-1":
            return 1
        return 0


def build_download_config(
    *,
    dataset: str | None = None,
    schema: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    skip_existing: bool = True,
) -> DownloadConfig:
    cfg = DownloadConfig(skip_existing=skip_existing)
    if dataset is not None:
        cfg.dataset = dataset
    if schema is not None:
        cfg.schema = schema
    if start_time is not None:
        cfg.start_time = start_time
    if end_time is not None:
        cfg.end_time = end_time
    return cfg
