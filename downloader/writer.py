from __future__ import annotations

from pathlib import Path

import pandas as pd

from StrategyBT.data.tick_loader import TickDataLoader
from StrategyBT.downloader.config import DownloadConfig


def tick_output_path(cfg: DownloadConfig, symbol: str, date: str) -> Path:
    loader = TickDataLoader(cfg.ticks_dir)
    return loader.get_tick_file_path(
        symbol=symbol,
        date=date,
        start=cfg.start_time,
        end=cfg.end_time,
        tz_name=cfg.tz_name,
    )


def l2_output_path(cfg: DownloadConfig, symbol: str, date: str) -> Path:
    safe_symbol = symbol.upper()
    safe_tz = cfg.tz_name.replace("/", "_")
    start_s = cfg.start_time.replace(":", "")
    end_s = cfg.end_time.replace(":", "")
    return cfg.l2_dir / f"{safe_symbol}_{date}_{safe_tz}_{start_s}-{end_s}_l2.csv"


def write_tick_csv(
    cfg: DownloadConfig,
    symbol: str,
    date: str,
    df: pd.DataFrame,
    *,
    force: bool = False,
) -> Path | None:
    out_path = tick_output_path(cfg, symbol, date)
    if out_path.exists() and cfg.skip_existing and not force:
        return None

    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return out_path


def write_l2_csv(
    cfg: DownloadConfig,
    symbol: str,
    date: str,
    df: pd.DataFrame,
    *,
    force: bool = False,
) -> Path | None:
    out_path = l2_output_path(cfg, symbol, date)
    if out_path.exists() and cfg.skip_existing and not force:
        return None

    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return out_path
