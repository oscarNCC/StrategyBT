from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_symbol_dates(
    symbols_csv: Path,
    *,
    symbol: str | None = None,
    date: str | None = None,
) -> list[tuple[str, str]]:
    if symbol and date:
        return [(symbol.upper(), date)]

    if not symbols_csv.exists():
        raise FileNotFoundError(f"Symbols file not found: {symbols_csv}")

    df = pd.read_csv(symbols_csv)
    if "Symbol" not in df.columns or "date" not in df.columns:
        raise ValueError(f"symbols.csv must include Symbol and date columns: {symbols_csv}")

    rows = df[["Symbol", "date"]].dropna()
    pairs: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for sym, dt in rows.itertuples(index=False):
        key = (str(sym).upper().strip(), str(dt).strip())
        if key in seen:
            continue
        seen.add(key)
        pairs.append(key)

    if symbol:
        sym = symbol.upper()
        pairs = [p for p in pairs if p[0] == sym]
    if date:
        pairs = [p for p in pairs if p[1] == date]

    return pairs
