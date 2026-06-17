from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from StrategyBT.api.review_service import build_review_response


TRADE_CSV = """Account,T/D,S/D,Currency,Type,Side,Symbol,Qty,Price,Exec Time,Comm,SEC,TAF,NSCC,Nasdaq,ECN Remove,ECN Add,Gross Proceeds,Net Proceeds,Clr Broker,Liq,Note
NCH69125,06/12/2026,06/15/2026,USD,2,B,RGTZ,80,3.82,09:45:51,0.49,0,0,0.03,0.01,0,0,-305.6,-306.1,VIRTU,,
NCH69125,06/12/2026,06/15/2026,USD,2,S,RGTZ,80,3.90,09:46:27,0.49,0.01,0.02,0.03,0.01,0,0,312.0,311.4,VIRTU,,
"""


def _make_tick_csv(path: Path) -> None:
    # 09:45:45 ET (UTC-4) -> 13:45:45 UTC on 2026-06-12
    base = int(datetime(2026, 6, 12, 13, 45, 40, tzinfo=timezone.utc).timestamp())
    rows = []
    for i in range(60):
        ts = base + i
        px = 3.80 + (i % 5) * 0.02
        rows.append({"ts_event": ts, "price": px, "size": 10})
    pd.DataFrame(rows).to_csv(path, index=False)


def _make_l2_csv(path: Path) -> None:
    base = int(datetime(2026, 6, 12, 13, 45, 40, tzinfo=timezone.utc).timestamp())
    rows = []
    for i in range(60):
        ts = base + i
        rows.append(
            {
                "ts_event": ts,
                "bid_px_0": 3.80,
                "bid_sz_0": 100,
                "bid_px_1": 3.79,
                "bid_sz_1": 200,
                "ask_px_0": 3.81,
                "ask_sz_0": 80,
                "ask_px_1": 3.82,
                "ask_sz_1": 150,
            }
        )
    pd.DataFrame(rows).to_csv(path, index=False)


def test_build_review_response_full_pipeline(tmp_path: Path) -> None:
    trade_csv = tmp_path / "trades.csv"
    trade_csv.write_text(TRADE_CSV, encoding="utf-8")
    tick_csv = tmp_path / "RGTZ_ticks.csv"
    _make_tick_csv(tick_csv)
    l2_csv = tmp_path / "RGTZ_l2.csv"
    _make_l2_csv(l2_csv)

    snap = build_review_response(
        symbol="RGTZ",
        trade_csv=trade_csv,
        tick_csv=tick_csv,
        l2_csv=l2_csv,
        start_time="09:30",
        end_time="10:00",
    )

    assert snap.symbol == "RGTZ"
    assert snap.trade_date == "2026-06-12"
    assert snap.missing_tick_file is False
    assert len(snap.trades) == 1
    trade = snap.trades[0]
    assert trade.entry_price == 3.82
    assert trade.exit_price == 3.90
    assert trade.gross_pnl > 0

    assert len(snap.bars_10s) > 0
    assert len(snap.bars_1m) > 0
    # 10s bars cover more granular buckets than 1m bars for the same span
    assert len(snap.bars_10s) >= len(snap.bars_1m)

    assert snap.has_level2 is True
    entry_key = f"entry:{trade.entry_time}"
    exit_key = f"exit:{trade.exit_time}"
    assert entry_key in snap.level2
    assert exit_key in snap.level2
    entry_snap = snap.level2[entry_key]
    assert len(entry_snap.bids) == 2
    assert entry_snap.bids[0] == [3.80, 100.0]
    assert entry_snap.asks[1] == [3.82, 150.0]


def test_build_review_response_missing_tick(tmp_path: Path) -> None:
    trade_csv = tmp_path / "trades.csv"
    trade_csv.write_text(TRADE_CSV, encoding="utf-8")

    snap = build_review_response(
        symbol="RGTZ",
        trade_csv=trade_csv,
        tick_csv=None,
        l2_csv=None,
        start_time="09:30",
        end_time="10:00",
    )

    assert snap.missing_tick_file is True
    assert len(snap.bars_10s) == 0
    assert len(snap.bars_1m) == 0
    assert snap.has_level2 is False
    # Trades are still parsed from the CSV even without tick data
    assert len(snap.trades) == 1
