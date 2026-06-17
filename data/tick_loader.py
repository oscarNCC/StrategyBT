from __future__ import annotations

import re
from datetime import datetime, time as time_type
from pathlib import Path
from typing import Iterator, Optional

import pandas as pd
import pytz

from StrategyBT.data.types import Tick


class TickDataLoader:
    """Locate tick CSV files under data/Layer1/Ticks."""

    def __init__(self, ticks_dir: Path, project_root: Optional[Path] = None) -> None:
        self.ticks_dir = ticks_dir
        self.project_root = project_root or ticks_dir.parents[2]

    def get_tick_file_path(
        self,
        symbol: str,
        date: str,
        start: str = "06:00",
        end: str = "10:00",
        tz_name: str = "America/New_York",
    ) -> Path:
        safe_symbol = symbol.upper()
        safe_tz = tz_name.replace("/", "_")
        start_s = start.replace(":", "")
        end_s = end.replace(":", "")
        return self.ticks_dir / f"{safe_symbol}_{date}_{safe_tz}_{start_s}-{end_s}_ticks.csv"

    def find_tick_file(
        self,
        symbol: str,
        date: str,
        required_start: str,
        required_end: str,
        tz_name: str = "America/New_York",
    ) -> Optional[Path]:
        exact = self.get_tick_file_path(symbol, date, required_start, required_end, tz_name)
        if exact.exists():
            return exact

        safe_symbol = symbol.upper()
        safe_tz = tz_name.replace("/", "_")
        pattern = re.compile(
            rf"^{re.escape(safe_symbol)}_{re.escape(date)}_{re.escape(safe_tz)}_(\d{{4}})-(\d{{4}})_ticks\.csv$",
            re.IGNORECASE,
        )

        def time_to_minutes(time_str: str) -> int:
            h, m = map(int, time_str.split(":"))
            return h * 60 + m

        req_start = time_to_minutes(required_start)
        req_end = time_to_minutes(required_end)
        if not self.ticks_dir.exists():
            return None

        for file_path in self.ticks_dir.glob(f"{safe_symbol}_{date}_{safe_tz}_*_ticks.csv"):
            match = pattern.match(file_path.name)
            if not match:
                continue
            file_start = f"{match.group(1)[:2]}:{match.group(1)[2:]}"
            file_end = f"{match.group(2)[:2]}:{match.group(2)[2:]}"
            if time_to_minutes(file_start) <= req_start and time_to_minutes(file_end) >= req_end:
                return file_path
        return None

    def iter_tick_files(self) -> list[tuple[str, str, Path]]:
        results: list[tuple[str, str, Path]] = []
        if not self.ticks_dir.exists():
            return results
        pat = re.compile(
            r"^([A-Za-z0-9]+)_(\d{4}-\d{2}-\d{2})_America_New_York_\d{4}-\d{4}_ticks\.csv$"
        )
        for path in sorted(self.ticks_dir.glob("*_ticks.csv")):
            m = pat.match(path.name)
            if m and path.stat().st_size >= 64:
                results.append((m.group(1).upper(), m.group(2), path))
        return results


def _parse_timestamp(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        sample = float(series.dropna().iloc[0]) if len(series.dropna()) else 0.0
        if sample > 1e15:
            return pd.to_datetime(series, unit="ns", utc=True)
        if sample > 1e12:
            return pd.to_datetime(series, unit="ms", utc=True)
        return pd.to_datetime(series, unit="s", utc=True)
    return pd.to_datetime(series, utc=True)


def _ny_time_range_to_utc(date_str: str, start_time: str, end_time: str) -> tuple[datetime, datetime]:
    ny_tz = pytz.timezone("America/New_York")
    d = datetime.fromisoformat(date_str).date()
    sh, sm = map(int, start_time.split(":"))
    eh, em = map(int, end_time.split(":"))
    start_ny = ny_tz.localize(datetime.combine(d, time_type(sh, sm)))
    end_ny = ny_tz.localize(datetime.combine(d, time_type(eh, em)))
    return start_ny.astimezone(pytz.UTC), end_ny.astimezone(pytz.UTC)


def load_ticks_dataframe(
    tick_csv: Path,
    start_time: str = "06:00",
    end_time: str = "10:00",
    date: Optional[str] = None,
) -> pd.DataFrame:
    df = pd.read_csv(tick_csv)
    if "ts_event" in df.columns:
        ts = _parse_timestamp(df["ts_event"])
    elif "timestamp" in df.columns:
        ts = _parse_timestamp(df["timestamp"])
    else:
        raise ValueError(f"No timestamp column in {tick_csv.name}")

    price_col = "price" if "price" in df.columns else "px"
    size_col = "size" if "size" in df.columns else "volume"
    if price_col not in df.columns:
        raise ValueError(f"No price column in {tick_csv.name}")

    out = pd.DataFrame(
        {
            "timestamp": ts,
            "price": df[price_col].astype(float),
            "size": df[size_col].astype(float) if size_col in df.columns else 0.0,
        }
    ).sort_values("timestamp").reset_index(drop=True)

    if date:
        start_utc, end_utc = _ny_time_range_to_utc(date, start_time, end_time)
        out = out[(out["timestamp"] >= start_utc) & (out["timestamp"] <= end_utc)]
    return out.reset_index(drop=True)


def iter_ticks_from_df(df: pd.DataFrame) -> Iterator[Tick]:
    for row in df.itertuples(index=False):
        ts = row.timestamp.to_pydatetime() if hasattr(row.timestamp, "to_pydatetime") else row.timestamp
        yield Tick(timestamp=ts, price=float(row.price), size=float(row.size))
