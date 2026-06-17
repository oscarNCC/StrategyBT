from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import pytz

from StrategyBT.config.backtest_config import StrategyBTConfig
from StrategyBT.data.bar_builder import BarBuilder
from StrategyBT.data.tick_loader import load_ticks_dataframe
from StrategyBT.data.types import Tick
from StrategyBT.engine.position import PositionSimulator
from StrategyBT.macro.manager import MacroPatternManager
from StrategyBT.micro.engine import MicroEngine
from StrategyBT.micro.indicators import StreamingIndicators


@dataclass
class ReplayResult:
    symbol: str
    date: str
    trades: list
    final_equity: float
    bars_processed: int = 0
    ticks_processed: int = 0
    entry_signals: int = 0


@dataclass
class TickReplayEngine:
    cfg: StrategyBTConfig
    macro: MacroPatternManager = field(init=False)
    indicators: StreamingIndicators = field(init=False)
    micro: MicroEngine = field(init=False)
    position: PositionSimulator = field(init=False)

    def __post_init__(self) -> None:
        self.macro = MacroPatternManager(self.cfg.macro)
        self.indicators = StreamingIndicators()
        self.micro = MicroEngine(self.cfg.micro)
        self.position = PositionSimulator(self.cfg)

    def run(self, symbol: str, date: str, tick_csv: Path) -> ReplayResult:
        df = load_ticks_dataframe(tick_csv, self.cfg.start_time, self.cfg.end_time, date=date)
        bar_builder = BarBuilder(interval_seconds=self.cfg.bar_interval_seconds)
        ny_tz = pytz.timezone("America/New_York")
        session_end = ny_tz.localize(
            datetime.combine(datetime.fromisoformat(date).date(), datetime.strptime(self.cfg.end_time, "%H:%M").time())
        )

        entry_signals = 0
        last_indicator_row = None

        for tick in self._iter_ticks(df):
            closed_bar, current_bar = bar_builder.update(tick)
            force_flat = self._should_force_flat(tick, session_end)

            if closed_bar is not None:
                last_indicator_row = self.indicators.update(closed_bar)
                self.macro.update(closed_bar, indicators=last_indicator_row)

            self.position.on_tick(tick, symbol, date, force_flat=force_flat)
            if self.position.position is not None or self.position.pending_entry:
                continue

            if not self.macro.is_entry_ready():
                continue
            if last_indicator_row is None:
                continue

            micro_result = self.micro.evaluate(last_indicator_row)
            if micro_result.all_passed:
                cond_str = ";".join(f"{k}={v}" for k, v in micro_result.conditions.items())
                self.position.request_entry(
                    tick,
                    macro_state=self.macro.current_state.value,
                    micro_conditions=cond_str,
                )
                self.macro.consume_entry_signal()
                entry_signals += 1

        if self.position.position is not None and len(df) > 0:
            last_row = df.iloc[-1]
            last_tick = Tick(
                timestamp=last_row.timestamp.to_pydatetime(),
                price=float(last_row.price),
                size=float(last_row.size),
            )
            self.position.on_tick(last_tick, symbol, date, force_flat=True)

        return ReplayResult(
            symbol=symbol,
            date=date,
            trades=list(self.position.closed_trades),
            final_equity=self.position.equity,
            ticks_processed=len(df),
            entry_signals=entry_signals,
        )

    @staticmethod
    def _iter_ticks(df):
        for row in df.itertuples(index=False):
            ts = row.timestamp.to_pydatetime() if hasattr(row.timestamp, "to_pydatetime") else row.timestamp
            yield Tick(timestamp=ts, price=float(row.price), size=float(row.size))

    @staticmethod
    def _should_force_flat(tick: Tick, session_end: datetime) -> bool:
        ts = tick.timestamp
        if ts.tzinfo is None:
            ts = pytz.UTC.localize(ts)
        end_utc = session_end.astimezone(pytz.UTC)
        return ts >= end_utc
