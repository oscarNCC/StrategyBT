from __future__ import annotations

import pandas as pd

PRICE_SCALE = 1_000_000_000
NS_PER_SECOND = 1_000_000_000


def transform_trades_df(df: pd.DataFrame) -> pd.DataFrame:
    """Convert Databento trades records to project tick CSV format."""
    if df.empty:
        return pd.DataFrame(columns=["ts_event", "price", "size"])

    price_col = "price" if "price" in df.columns else None
    size_col = "size" if "size" in df.columns else None
    ts_col = "ts_event" if "ts_event" in df.columns else None

    if price_col is None or ts_col is None:
        raise ValueError("Databento trades data must include ts_event and price columns")

    ts = pd.to_numeric(df[ts_col], errors="coerce")
    sample = float(ts.dropna().iloc[0]) if len(ts.dropna()) else 0.0
    if sample > 1e15:
        ts_seconds = (ts // NS_PER_SECOND).astype("int64")
    elif sample > 1e12:
        ts_seconds = (ts // 1_000).astype("int64")
    else:
        ts_seconds = ts.astype("int64")

    price = pd.to_numeric(df[price_col], errors="coerce")
    price_sample = float(price.dropna().iloc[0]) if len(price.dropna()) else 0.0
    if price_sample > 1_000:
        price = price / PRICE_SCALE

    if size_col is not None:
        size = pd.to_numeric(df[size_col], errors="coerce").fillna(0).astype("int64")
    else:
        size = pd.Series(0, index=df.index, dtype="int64")

    out = pd.DataFrame(
        {
            "ts_event": ts_seconds,
            "price": price.astype(float),
            "size": size,
        }
    ).dropna(subset=["ts_event", "price"])

    return out.sort_values("ts_event").reset_index(drop=True)
