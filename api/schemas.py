from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class BacktestRunRequest(BaseModel):
    symbol: str
    date: str
    start: Optional[str] = None
    end: Optional[str] = None
    macro: Optional[dict[str, Any]] = None
    micro: Optional[dict[str, Any]] = None
    position: Optional[dict[str, Any]] = None


class BarPoint(BaseModel):
    time: int
    open: float
    high: float
    low: float
    close: float
    volume: Optional[float] = None
    ema_9: Optional[float] = None
    vwap: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_hist: Optional[float] = None
    vol_ma: Optional[float] = None


class ChartMarker(BaseModel):
    time: int
    position: str
    color: str
    shape: str
    text: str


class TradeRecord(BaseModel):
    symbol: str
    date: str
    entry_time: str
    exit_time: str
    entry_price: float
    exit_price: float
    shares: int
    gross_pnl: float
    commission: float
    net_pnl: float
    macro_state: str
    micro_conditions: str
    exit_reason: str


class ChartResponse(BaseModel):
    symbol: str
    date: str
    record_id: Optional[str] = None
    bars: list[BarPoint]
    markers: list[ChartMarker]
    trades: list[TradeRecord]
    config: dict[str, Any] = Field(default_factory=dict)


class BacktestRunResponse(BaseModel):
    record_id: str
    symbol: str
    date: str
    trades: list[TradeRecord]
    chart: ChartResponse
    ticks_processed: int
    entry_signals: int
    final_equity: float


class RecordInfo(BaseModel):
    record_id: str
    filename: str
    modified_at: str
    trade_count: int


class SymbolDateItem(BaseModel):
    symbol: str
    date: str


class ConfigDefaultsResponse(BaseModel):
    values: dict[str, Any]
    field_schema: dict[str, Any]


class RealTrade(BaseModel):
    symbol: str
    trade_date: str
    entry_time: str
    exit_time: str
    entry_price: float
    exit_price: float
    shares: int
    gross_pnl: float
    net_pnl: float
    side: str = "long"


class Level2Snapshot(BaseModel):
    timestamp: int
    bids: list[list[float]] = Field(default_factory=list)
    asks: list[list[float]] = Field(default_factory=list)


class ReviewSnapshot(BaseModel):
    symbol: str
    trade_date: str
    trade_file: Optional[str] = None
    trades: list[RealTrade] = Field(default_factory=list)
    bars_10s: list[BarPoint] = Field(default_factory=list)
    bars_1m: list[BarPoint] = Field(default_factory=list)
    level2: dict[str, Level2Snapshot] = Field(default_factory=dict)
    has_level2: bool = False
    missing_tick_file: bool = False
