from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from StrategyBT.config.backtest_config import StrategyBTConfig
from StrategyBT.data.types import Tick


def calculate_commission(shares: int, price: float) -> float:
    """Simplified IBKR tiered commission (first tier)."""
    per_share = 0.0035
    min_fee = 0.35
    max_pct = 0.01
    raw = shares * per_share
    capped = min(raw, shares * price * max_pct)
    return max(min_fee, capped)


@dataclass
class PositionState:
    symbol: str
    shares: int
    entry_price: float
    entry_time: datetime
    stop_loss: float
    trail_high: float
    macro_state: str = ""
    micro_conditions: str = ""


@dataclass
class ClosedTrade:
    symbol: str
    date: str
    entry_time: datetime
    exit_time: datetime
    entry_price: float
    exit_price: float
    shares: int
    gross_pnl: float
    commission: float
    net_pnl: float
    macro_state: str
    micro_conditions: str
    exit_reason: str


@dataclass
class PositionSimulator:
    cfg: StrategyBTConfig
    equity: float = field(init=False)
    position: Optional[PositionState] = None
    closed_trades: list[ClosedTrade] = field(default_factory=list)
    pending_entry: bool = False
    pending_macro_state: str = ""
    pending_micro_conditions: str = ""

    def __post_init__(self) -> None:
        self.equity = float(self.cfg.initial_equity)

    def request_entry(self, tick: Tick, macro_state: str, micro_conditions: str) -> None:
        if self.position is not None or self.pending_entry:
            return
        self.pending_entry = True
        self.pending_macro_state = macro_state
        self.pending_micro_conditions = micro_conditions

    def on_tick(self, tick: Tick, symbol: str, date: str, force_flat: bool = False) -> None:
        if self.pending_entry and self.position is None:
            self._open_position(tick, symbol, date)
            self.pending_entry = False
            return

        if self.position is None:
            return

        if force_flat:
            self._close_position(tick, date, "force_flat")
            return

        px = float(tick.price)
        if px > self.position.trail_high:
            self.position.trail_high = px
            new_stop = px - float(self.cfg.trail_start_offset)
            if new_stop > self.position.stop_loss:
                steps = int((new_stop - self.position.stop_loss) / float(self.cfg.trail_step))
                if steps > 0:
                    self.position.stop_loss += steps * float(self.cfg.trail_step)

        if px <= self.position.stop_loss:
            self._close_position(tick, date, "stop_loss")

    def _open_position(self, tick: Tick, symbol: str, date: str) -> None:
        px = float(tick.price)
        if px <= 0:
            return
        shares = max(1, int(float(self.cfg.fixed_dollar_amount) / px))
        stop = px - float(self.cfg.stop_loss_offset)
        self.position = PositionState(
            symbol=symbol,
            shares=shares,
            entry_price=px,
            entry_time=tick.timestamp,
            stop_loss=stop,
            trail_high=px,
            macro_state=self.pending_macro_state,
            micro_conditions=self.pending_micro_conditions,
        )
        comm = calculate_commission(shares, px)
        self.equity -= comm

    def _close_position(self, tick: Tick, date: str, reason: str) -> None:
        if self.position is None:
            return
        pos = self.position
        exit_px = float(tick.price)
        gross = (exit_px - pos.entry_price) * pos.shares
        comm_entry = calculate_commission(pos.shares, pos.entry_price)
        comm_exit = calculate_commission(pos.shares, exit_px)
        commission = comm_entry + comm_exit
        net = gross - commission
        self.equity += gross - comm_exit
        self.closed_trades.append(
            ClosedTrade(
                symbol=pos.symbol,
                date=date,
                entry_time=pos.entry_time,
                exit_time=tick.timestamp,
                entry_price=pos.entry_price,
                exit_price=exit_px,
                shares=pos.shares,
                gross_pnl=gross,
                commission=commission,
                net_pnl=net,
                macro_state=pos.macro_state,
                micro_conditions=pos.micro_conditions,
                exit_reason=reason,
            )
        )
        self.position = None
