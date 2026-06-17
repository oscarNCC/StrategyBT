from __future__ import annotations

import tempfile
from pathlib import Path

from StrategyBT.api.real_trade_parser import (
    parse_real_trade_csv,
    parse_real_trades,
    pair_fills_to_trades,
)
from StrategyBT.api.schemas import RealTrade


SAMPLE_CSV = """Account,T/D,S/D,Currency,Type,Side,Symbol,Qty,Price,Exec Time,Comm,SEC,TAF,NSCC,Nasdaq,ECN Remove,ECN Add,Gross Proceeds,Net Proceeds,Clr Broker,Liq,Note
NCH69125,06/12/2026,06/15/2026,USD,2,B,RGTZ,80,3.819625,09:45:51,0.49,0,0,0.03,0.01,0,0,-305.57,-306.10,VIRTU,,
NCH69125,06/12/2026,06/15/2026,USD,2,S,RGTZ,80,3.760125,09:46:27,0.49,0.01,0.02,0.03,0.01,0,0,300.81,300.25,VIRTU,,
NCH69125,06/12/2026,06/15/2026,USD,2,B,CUPR,80,5.779875,09:48:02,0.49,0,0,0.03,0.01,0,0,-462.39,-462.92,VIRTU,,
NCH69125,06/12/2026,06/15/2026,USD,2,S,CUPR,80,6.53,09:48:15,0.49,0.02,0.02,0.03,0.01,0,0,522.4,521.83,VIRTU,2,
"""


def _write_csv() -> Path:
    tmp = Path(tempfile.mkstemp(suffix=".csv")[1])
    tmp.write_text(SAMPLE_CSV, encoding="utf-8")
    return tmp


def test_parse_real_trade_csv_extracts_all_fills() -> None:
    fills = parse_real_trade_csv(_write_csv())
    assert len(fills) == 4
    # parse_real_trade_csv sorts by (symbol, exec_time); CUPR < RGTZ alphabetically
    assert [f.symbol for f in fills] == ["CUPR", "CUPR", "RGTZ", "RGTZ"]
    assert [f.side for f in fills] == ["B", "S", "B", "S"]
    rgtz_buy = next(f for f in fills if f.symbol == "RGTZ" and f.side == "B")
    assert rgtz_buy.trade_date == "2026-06-12"
    assert rgtz_buy.price == 3.819625
    assert rgtz_buy.qty == 80


def test_pair_fills_basic_round_trip() -> None:
    trades = parse_real_trades(_write_csv())
    assert len(trades) == 2

    rgtz = trades[0]
    assert isinstance(rgtz, RealTrade)
    assert rgtz.symbol == "RGTZ"
    assert rgtz.shares == 80
    assert rgtz.entry_price == 3.819625
    assert rgtz.exit_price == 3.760125
    assert rgtz.entry_time.startswith("2026-06-12T09:45:51")
    assert rgtz.exit_time.startswith("2026-06-12T09:46:27")
    # RGTZ is a loss: exit < entry
    assert rgtz.gross_pnl < 0
    assert rgtz.net_pnl < 0


def test_pair_fills_cupr_is_profit() -> None:
    trades = parse_real_trades(_write_csv(), symbol="CUPR")
    assert len(trades) == 1
    cupr = trades[0]
    assert cupr.symbol == "CUPR"
    assert cupr.gross_pnl > 0
    assert cupr.net_pnl > 0


def test_partial_close_splits_lot() -> None:
    # Buy 100, sell 60, sell 40 -> two trades
    fills_data = [
        ("B", "ABC", 100, 10.0, "09:30:00", -1000.0),
        ("S", "ABC", 60, 11.0, "09:31:00", 660.0),
        ("S", "ABC", 40, 12.0, "09:32:00", 480.0),
    ]
    from StrategyBT.api.real_trade_parser import RawFill
    from datetime import datetime
    import pytz

    et = pytz.timezone("America/New_York")
    fills = [
        RawFill(
            symbol=s,
            side=side,
            qty=qty,
            price=price,
            exec_time=et.localize(datetime(2026, 6, 12, *map(int, t.split(":")))),
            trade_date="2026-06-12",
            net_proceeds=net,
            is_liquidation=False,
        )
        for side, s, qty, price, t, net in fills_data
    ]
    trades = pair_fills_to_trades(fills)
    assert len(trades) == 2
    assert {t.shares for t in trades} == {60, 40}
    assert all(t.entry_price == 10.0 for t in trades)


def test_sell_without_buy_is_skipped() -> None:
    from StrategyBT.api.real_trade_parser import RawFill
    from datetime import datetime
    import pytz

    et = pytz.timezone("America/New_York")
    fills = [
        RawFill(
            symbol="XYZ",
            side="S",
            qty=50,
            price=10.0,
            exec_time=et.localize(datetime(2026, 6, 12, 9, 30, 0)),
            trade_date="2026-06-12",
            net_proceeds=500.0,
            is_liquidation=False,
        ),
    ]
    trades = pair_fills_to_trades(fills)
    assert trades == []
