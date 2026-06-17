from __future__ import annotations

from datetime import datetime, time as time_type

import pandas as pd
import pytz

from StrategyBT.downloader.config import DownloadConfig
from StrategyBT.downloader.transform import transform_trades_df


def et_range_to_utc_iso(
    date: str,
    start_time: str,
    end_time: str,
    tz_name: str = "America/New_York",
) -> tuple[str, str]:
    """Convert ET session window to UTC ISO strings for Databento API requests."""
    tz = pytz.timezone(tz_name)
    d = datetime.fromisoformat(date).date()
    sh, sm = map(int, start_time.split(":"))
    eh, em = map(int, end_time.split(":"))
    start_et = tz.localize(datetime.combine(d, time_type(sh, sm)))
    end_et = tz.localize(datetime.combine(d, time_type(eh, em)))
    start_utc = start_et.astimezone(pytz.UTC).strftime("%Y-%m-%dT%H:%M:%S")
    end_utc = end_et.astimezone(pytz.UTC).strftime("%Y-%m-%dT%H:%M:%S")
    return start_utc, end_utc


def fetch_trades(
    cfg: DownloadConfig,
    symbol: str,
    date: str,
) -> pd.DataFrame:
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
    return transform_trades_df(data.to_df())
