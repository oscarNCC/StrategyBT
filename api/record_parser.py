from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from StrategyBT.api.schemas import TradeRecord


def parse_config_header(lines: list[str]) -> dict[str, str]:
    config: dict[str, str] = {}
    for line in lines:
        if not line.startswith("#"):
            break
        m = re.match(r"#\s*([^:]+):\s*(.+)", line.strip())
        if m:
            config[m.group(1).strip()] = m.group(2).strip()
    return config


def parse_trades_csv(csv_path: Path) -> tuple[list[TradeRecord], dict[str, str]]:
    if not csv_path.exists():
        return [], {}

    with open(csv_path, encoding="utf-8", errors="replace") as f:
        all_lines = f.readlines()

    config = parse_config_header(all_lines)
    data_lines = [ln for ln in all_lines if not ln.startswith("#") and ln.strip()]
    if len(data_lines) < 2:
        return [], config

    reader = csv.DictReader(data_lines)
    trades: list[TradeRecord] = []
    for row in reader:
        if not row.get("Symbol"):
            continue
        trades.append(
            TradeRecord(
                symbol=row["Symbol"],
                date=row["Date"],
                entry_time=row["EntryTime"],
                exit_time=row["ExitTime"],
                entry_price=float(row["EntryPrice"]),
                exit_price=float(row["ExitPrice"]),
                shares=int(row["Shares"]),
                gross_pnl=float(row["GrossPnL"]),
                commission=float(row["Commission"]),
                net_pnl=float(row["NetPnL"]),
                macro_state=row.get("MacroState", ""),
                micro_conditions=row.get("MicroConditions", ""),
                exit_reason=row.get("ExitReason", ""),
            )
        )
    return trades, config


def list_record_files(records_dir: Path) -> list[Path]:
    if not records_dir.exists():
        return []
    return sorted(records_dir.glob("backtest_*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)


def record_id_from_path(path: Path) -> str:
    return path.stem.replace("backtest_", "")


def find_record_path(records_dir: Path, record_id: str) -> Path | None:
    candidate = records_dir / f"backtest_{record_id}.csv"
    if candidate.exists():
        return candidate
    for path in list_record_files(records_dir):
        if record_id_from_path(path) == record_id:
            return path
    return None


def closed_trade_to_record(trade: Any) -> TradeRecord:
    return TradeRecord(
        symbol=trade.symbol,
        date=trade.date,
        entry_time=trade.entry_time.isoformat(),
        exit_time=trade.exit_time.isoformat(),
        entry_price=trade.entry_price,
        exit_price=trade.exit_price,
        shares=trade.shares,
        gross_pnl=trade.gross_pnl,
        commission=trade.commission,
        net_pnl=trade.net_pnl,
        macro_state=trade.macro_state,
        micro_conditions=trade.micro_conditions,
        exit_reason=trade.exit_reason,
    )
