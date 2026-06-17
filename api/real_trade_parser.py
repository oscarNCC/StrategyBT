from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import pytz

from StrategyBT.api.schemas import RealTrade

ET_TZ = pytz.timezone("America/New_York")


@dataclass
class RawFill:
    symbol: str
    side: str  # "B" or "S"
    qty: int
    price: float
    exec_time: datetime  # tz-aware (ET)
    trade_date: str  # YYYY-MM-DD
    net_proceeds: float
    is_liquidation: bool


def _parse_trade_date(td_str: str) -> str:
    """Convert MM/DD/YYYY broker trade date to ISO YYYY-MM-DD."""
    dt = datetime.strptime(td_str.strip(), "%m/%d/%Y")
    return dt.strftime("%Y-%m-%d")


def _parse_exec_time(date_iso: str, time_str: str) -> datetime:
    """Combine trade date (YYYY-MM-DD) with HH:MM:SS exec time, localize to ET."""
    d = datetime.fromisoformat(date_iso).date()
    h, m, s = map(int, time_str.strip().split(":"))
    return ET_TZ.localize(datetime.combine(d, datetime.min.time()).replace(hour=h, minute=m, second=s))


def parse_real_trade_csv(csv_path: Path) -> list[RawFill]:
    """Read a broker TradeHistory CSV into raw execution fills."""
    fills: list[RawFill] = []
    if not csv_path.exists():
        return fills

    with open(csv_path, encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            symbol = (row.get("Symbol") or "").strip().upper()
            side = (row.get("Side") or "").strip().upper()
            if not symbol or side not in ("B", "S"):
                continue
            try:
                qty = int(float(row.get("Qty") or 0))
                price = float(row.get("Price") or 0.0)
                net_proceeds = float(row.get("Net Proceeds") or 0.0)
            except (ValueError, TypeError):
                continue
            if qty <= 0:
                continue

            trade_date = _parse_trade_date(row.get("T/D", ""))
            exec_time = _parse_exec_time(trade_date, row.get("Exec Time", ""))
            liq_raw = (row.get("Liq") or "").strip()
            fills.append(
                RawFill(
                    symbol=symbol,
                    side=side,
                    qty=qty,
                    price=price,
                    exec_time=exec_time,
                    trade_date=trade_date,
                    net_proceeds=net_proceeds,
                    is_liquidation=bool(liq_raw),
                )
            )

    fills.sort(key=lambda fl: (fl.symbol, fl.exec_time))
    return fills


def pair_fills_to_trades(fills: list[RawFill]) -> list[RealTrade]:
    """Pair Buy fills with subsequent Sell fills into RealTrade records.

    Matching policy (FIFO per symbol):
      - Maintain a queue of open buy lots per symbol.
      - Each sell consumes from the front of the queue, splitting when the
        sell qty exceeds the head lot (partial close / partial entry).
      - If a sell has no matching open buy (naked short), skip it.

    Returns trades sorted by entry_time then exit_time.
    """
    open_buys: dict[str, list[RawFill]] = {}
    trades: list[RealTrade] = []

    def _open_lot(symbol: str, fill: RawFill) -> None:
        open_buys.setdefault(symbol, []).append(fill)

    def _consume(
        symbol: str,
        sell: RawFill,
        remaining: int,
        net_proceeds_remaining: float,
    ) -> int:
        queue = open_buys.get(symbol, [])
        while remaining > 0 and queue:
            head = queue[0]
            lot_qty = head.qty
            matched = min(remaining, lot_qty)

            if matched == lot_qty:
                queue.pop(0)
                buy_net = head.net_proceeds
            else:
                # Partial close of an open lot: split the head lot.
                ratio = matched / lot_qty
                buy_net = head.net_proceeds * ratio
                head.qty = lot_qty - matched
                head.net_proceeds = head.net_proceeds * (1 - ratio)

            sell_net = net_proceeds_remaining * (matched / remaining) if remaining else 0.0
            gross_pnl = (sell.price - head.price) * matched
            net_pnl = buy_net + sell_net  # buy_net is negative, sell_net positive

            trades.append(
                RealTrade(
                    symbol=symbol,
                    trade_date=head.trade_date,
                    entry_time=head.exec_time.isoformat(),
                    exit_time=sell.exec_time.isoformat(),
                    entry_price=head.price,
                    exit_price=sell.price,
                    shares=matched,
                    gross_pnl=round(gross_pnl, 6),
                    net_pnl=round(net_pnl, 6),
                    side="long",
                )
            )

            remaining -= matched
            net_proceeds_remaining -= sell_net
        return remaining

    # Process fills in chronological order across all symbols.
    for fill in sorted(fills, key=lambda fl: fl.exec_time):
        if fill.side == "B":
            _open_lot(fill.symbol, fill)
        else:  # sell
            _consume(fill.symbol, fill, fill.qty, fill.net_proceeds)

    trades.sort(key=lambda t: (t.entry_time, t.exit_time))
    return trades


def parse_real_trades(csv_path: Path, symbol: Optional[str] = None) -> list[RealTrade]:
    """Parse a TradeHistory CSV and return paired RealTrade records.

    If symbol is given, only that symbol's trades are returned.
    """
    fills = parse_real_trade_csv(csv_path)
    if symbol:
        fills = [fl for fl in fills if fl.symbol == symbol.upper()]
    return pair_fills_to_trades(fills)


def list_trade_history_files(directory: Path) -> list[Path]:
    """List broker TradeHistory CSV files under directory, newest first."""
    if not directory.exists():
        return []
    return sorted(
        directory.glob("TradeHistory*.csv"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
