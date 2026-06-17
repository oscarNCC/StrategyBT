from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_WORKSPACE_ROOT = _REPO_ROOT.parent
if str(_WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(_WORKSPACE_ROOT))

from StrategyBT.config.paths import L2_DIR, RECORDS_DIR, REAL_TRADES_DIR, TICKS_DIR

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from StrategyBT.api.chart_service import build_chart_response, load_chart_from_record
from StrategyBT.api.real_trade_parser import list_trade_history_files
from StrategyBT.api.record_parser import (
    closed_trade_to_record,
    find_record_path,
    list_record_files,
    parse_trades_csv,
    record_id_from_path,
)
from StrategyBT.api.review_service import build_review_response
from StrategyBT.api.schemas import (
    BacktestRunRequest,
    BacktestRunResponse,
    ChartResponse,
    ConfigDefaultsResponse,
    RecordInfo,
    ReviewSnapshot,
    SymbolDateItem,
)
from StrategyBT.config.backtest_config import build_config, build_config_from_request
from StrategyBT.config.config_builder import full_config_defaults
from StrategyBT.config.config_schema import config_field_metadata
from StrategyBT.data.level2_loader import Level2Loader
from StrategyBT.data.tick_loader import TickDataLoader
from StrategyBT.engine.recorder import TradeRecorder
from StrategyBT.engine.replay import TickReplayEngine

_TICKS_DIR = TICKS_DIR
_RECORDS_DIR = RECORDS_DIR
_L2_DIR = L2_DIR
_REAL_TRADES_DIR = REAL_TRADES_DIR

app = FastAPI(title="StrategyBT API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _loader() -> TickDataLoader:
    return TickDataLoader(_TICKS_DIR)


def _resolve_tick_path(symbol: str, date: str, start: str, end: str) -> Path:
    loader = _loader()
    path = loader.find_tick_file(symbol, date, start, end)
    if path is None or not path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Tick file not found for {symbol} {date} ({start}-{end})",
        )
    return path


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/config/defaults", response_model=ConfigDefaultsResponse)
def get_config_defaults() -> ConfigDefaultsResponse:
    return ConfigDefaultsResponse(
        values=full_config_defaults(),
        field_schema=config_field_metadata(),
    )


@app.get("/api/symbols", response_model=list[SymbolDateItem])
def list_symbols() -> list[SymbolDateItem]:
    loader = _loader()
    return [SymbolDateItem(symbol=sym, date=dt) for sym, dt, _ in loader.iter_tick_files()]


@app.get("/api/records", response_model=list[RecordInfo])
def list_records() -> list[RecordInfo]:
    items: list[RecordInfo] = []
    for path in list_record_files(_RECORDS_DIR):
        trades, _ = parse_trades_csv(path)
        mtime = datetime_from_path(path)
        items.append(
            RecordInfo(
                record_id=record_id_from_path(path),
                filename=path.name,
                modified_at=mtime,
                trade_count=len(trades),
            )
        )
    return items


def datetime_from_path(path: Path) -> str:
    from datetime import datetime

    return datetime.fromtimestamp(path.stat().st_mtime).isoformat()


@app.post("/api/backtest/run", response_model=BacktestRunResponse)
def run_backtest(req: BacktestRunRequest) -> BacktestRunResponse:
    cfg = build_config_from_request(
        {
            "macro": req.macro,
            "micro": req.micro,
            "position": req.position,
        }
    )
    if req.start:
        cfg.start_time = req.start
    if req.end:
        cfg.end_time = req.end

    symbol = req.symbol.upper()
    tick_path = _resolve_tick_path(symbol, req.date, cfg.start_time, cfg.end_time)

    recorder = TradeRecorder(_RECORDS_DIR, cfg)
    recorder.write_config_header()

    engine = TickReplayEngine(cfg)
    result = engine.run(symbol, req.date, tick_path)
    recorder.write_trades(result.trades)
    total_pnl = sum(t.net_pnl for t in result.trades)
    recorder.write_summary(
        {
            "TotalTrades": len(result.trades),
            "TotalNetPnL": f"${total_pnl:.2f}",
            "FinalEquity": f"${result.final_equity:.2f}",
        }
    )

    record_id = record_id_from_path(recorder.csv_path)
    trade_records = [closed_trade_to_record(t) for t in result.trades]
    _, config = parse_trades_csv(recorder.csv_path)
    chart = build_chart_response(
        symbol=symbol,
        date=req.date,
        tick_csv=tick_path,
        trades=trade_records,
        config=config,
        record_id=record_id,
        start_time=cfg.start_time,
        end_time=cfg.end_time,
    )

    return BacktestRunResponse(
        record_id=record_id,
        symbol=symbol,
        date=req.date,
        trades=trade_records,
        chart=chart,
        ticks_processed=result.ticks_processed,
        entry_signals=result.entry_signals,
        final_equity=result.final_equity,
    )


@app.get("/api/review/files", response_model=list[str])
def list_trade_files() -> list[str]:
    """List available broker TradeHistory CSV filenames (newest first)."""
    return [p.name for p in list_trade_history_files(_REAL_TRADES_DIR)]


@app.get("/api/review", response_model=ReviewSnapshot)
def get_review(
    symbol: str = Query(...),
    trade_file: str = Query(..., description="TradeHistory CSV filename under RealTradeRecord/"),
    date: str | None = Query(None, description="Optional YYYY-MM-DD override"),
    start: str | None = Query(None),
    end: str | None = Query(None),
) -> ReviewSnapshot:
    cfg = build_config()
    start_time = start or cfg.start_time
    end_time = end or cfg.end_time
    symbol = symbol.upper()

    trade_csv = _REAL_TRADES_DIR / trade_file
    if not trade_csv.exists():
        raise HTTPException(status_code=404, detail=f"Trade file not found: {trade_file}")

    loader = TickDataLoader(_TICKS_DIR)
    # Peek at trades to infer the date if caller did not provide it.
    from StrategyBT.api.real_trade_parser import parse_real_trades

    peeked = parse_real_trades(trade_csv, symbol=symbol)
    inferred_date = date or (peeked[0].trade_date if peeked else "")

    tick_path: Path | None = loader.find_tick_file(symbol, inferred_date, start_time, end_time)
    if tick_path is None or not tick_path.exists():
        tick_path = None

    l2_loader = Level2Loader(_L2_DIR)
    l2_path = l2_loader.find_l2_file(symbol, inferred_date, start_time, end_time)

    return build_review_response(
        symbol=symbol,
        trade_csv=trade_csv,
        tick_csv=tick_path,
        l2_csv=l2_path,
        start_time=start_time,
        end_time=end_time,
    )


@app.get("/api/chart", response_model=ChartResponse)
def get_chart(
    symbol: str = Query(...),
    date: str = Query(...),
    record_id: str | None = Query(None),
    start: str | None = Query(None),
    end: str | None = Query(None),
) -> ChartResponse:
    cfg = build_config()
    start_time = start or cfg.start_time
    end_time = end or cfg.end_time
    symbol = symbol.upper()
    tick_path = _resolve_tick_path(symbol, date, start_time, end_time)

    if record_id:
        record_path = find_record_path(_RECORDS_DIR, record_id)
        if record_path is None:
            raise HTTPException(status_code=404, detail=f"Record not found: {record_id}")
        return load_chart_from_record(
            symbol, date, tick_path, record_path, start_time, end_time
        )

    trades, config = [], {}
    if list_record_files(_RECORDS_DIR):
        latest = list_record_files(_RECORDS_DIR)[0]
        all_trades, config = parse_trades_csv(latest)
        trades = [t for t in all_trades if t.symbol.upper() == symbol and t.date == date]

    return build_chart_response(
        symbol=symbol,
        date=date,
        tick_csv=tick_path,
        trades=trades,
        config=config,
        start_time=start_time,
        end_time=end_time,
    )
