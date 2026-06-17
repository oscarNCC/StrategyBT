from __future__ import annotations

from datetime import datetime, time as time_type

import pandas as pd
import pytz

from StrategyBT.downloader.config import DownloadConfig

PRICE_SCALE = 1_000_000_000
NS_PER_SECOND = 1_000_000_000


def et_range_to_utc_iso(
    date: str,
    start_time: str,
    end_time: str,
    tz_name: str = "America/New_York",
) -> tuple[str, str]:
    tz = pytz.timezone(tz_name)
    d = datetime.fromisoformat(date).date()
    sh, sm = map(int, start_time.split(":"))
    eh, em = map(int, end_time.split(":"))
    start_et = tz.localize(datetime.combine(d, time_type(sh, sm)))
    end_et = tz.localize(datetime.combine(d, time_type(eh, em)))
    start_utc = start_et.astimezone(pytz.UTC).strftime("%Y-%m-%dT%H:%M:%S")
    end_utc = end_et.astimezone(pytz.UTC).strftime("%Y-%m-%dT%H:%M:%S")
    return start_utc, end_utc


def _find_level_columns(df: pd.DataFrame, side: str, levels: int) -> list[tuple[int, str, str]]:
    """Resolve (level_index, px_col, sz_col) tuples for a bid/ask side.

    Databento MBP DataFrames expose either flat columns (`bid_px_00`,
    `bid_sz_00`) or nested arrays depending on the client version. We support
    the common flat layout used by `to_df()` for MBP schemas.
    """
    found: list[tuple[int, str, str]] = []
    for lvl in range(levels):
        lvl2 = f"{lvl:02d}"
        lvl1 = str(lvl)
        px_candidates = [f"{side}_px_{lvl2}", f"{side}_px_{lvl1}", f"{side}_px_{lvl}"]
        sz_candidates = [f"{side}_sz_{lvl2}", f"{side}_sz_{lvl1}", f"{side}_sz_{lvl}", f"{side}_ct_{lvl2}"]
        px_col = next((c for c in px_candidates if c in df.columns), None)
        sz_col = next((c for c in sz_candidates if c in df.columns), None)
        if px_col is not None and sz_col is not None:
            found.append((lvl, px_col, sz_col))
    return found


def transform_l2_df(df: pd.DataFrame, levels: int = 10) -> pd.DataFrame:
    """Convert a Databento MBP DataFrame into a flat Level 2 CSV layout.

    Output columns:
        ts_event, bid_px_0..N-1, bid_sz_0..N-1, ask_px_0..N-1, ask_sz_0..N-1
    """
    if df.empty:
        cols = ["ts_event"]
        for side in ("bid", "ask"):
            for lvl in range(levels):
                cols += [f"{side}_px_{lvl}", f"{side}_sz_{lvl}"]
        return pd.DataFrame(columns=cols)

    if "ts_event" not in df.columns:
        raise ValueError("Level 2 data must include ts_event column")

    ts = pd.to_numeric(df["ts_event"], errors="coerce")
    sample = float(ts.dropna().iloc[0]) if len(ts.dropna()) else 0.0
    if sample > 1e15:
        ts_seconds = (ts // NS_PER_SECOND).astype("int64")
    elif sample > 1e12:
        ts_seconds = (ts // 1_000).astype("int64")
    else:
        ts_seconds = ts.astype("int64")

    out = pd.DataFrame({"ts_event": ts_seconds})

    for side in ("bid", "ask"):
        resolved = _find_level_columns(df, side, levels)
        for lvl in range(levels):
            match = next((m for m in resolved if m[0] == lvl), None)
            if match is None:
                out[f"{side}_px_{lvl}"] = 0.0
                out[f"{side}_sz_{lvl}"] = 0
                continue
            _, px_col, sz_col = match
            px = pd.to_numeric(df[px_col], errors="coerce")
            px_sample = float(px.dropna().iloc[0]) if len(px.dropna()) else 0.0
            if px_sample > 1_000:
                px = px / PRICE_SCALE
            sz = pd.to_numeric(df[sz_col], errors="coerce").fillna(0)
            sz_sample = float(sz.dropna().iloc[0]) if len(sz.dropna()) else 0.0
            if sz_sample > 1_000_000:
                sz = sz / PRICE_SCALE
            out[f"{side}_px_{lvl}"] = px.astype(float)
            out[f"{side}_sz_{lvl}"] = sz.astype(int)

    return out.dropna(subset=["ts_event"]).sort_values("ts_event").reset_index(drop=True)


def fetch_l2(cfg: DownloadConfig, symbol: str, date: str) -> pd.DataFrame:
    """Download MBP-N level 2 book snapshots from Databento."""
    import databento as db

    start, end = et_range_to_utc_iso(date, cfg.start_time, cfg.end_time, cfg.tz_name)
    client = db.Historical(cfg.api_key())
    data = client.timeseries.get_range(
        dataset=cfg.dataset,
        schema=cfg.schema,
        symbols=[symbol.upper()],
        stype_in=cfg.stype_in,
        start=start,
        end=end,
    )
    return transform_l2_df(data.to_df(), levels=cfg.levels)
