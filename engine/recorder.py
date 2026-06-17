from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from StrategyBT.config.backtest_config import StrategyBTConfig
from StrategyBT.engine.position import ClosedTrade


class TradeRecorder:
    def __init__(self, records_dir: Path, cfg: StrategyBTConfig) -> None:
        self.records_dir = records_dir
        self.records_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.csv_path = self.records_dir / f"backtest_{ts}.csv"
        self.cfg = cfg
        self._header_written = False

    def write_config_header(self) -> None:
        with open(self.csv_path, "w", encoding="utf-8") as f:
            f.write("# StrategyBT Configuration\n")
            f.write(f"# Initial Equity: ${self.cfg.initial_equity:.2f}\n")
            f.write(f"# Fixed Dollar Amount: ${self.cfg.fixed_dollar_amount:.2f}\n")
            f.write(f"# Stop Loss Offset: ${self.cfg.stop_loss_offset:.2f}\n")
            f.write(f"# Trail Step: ${self.cfg.trail_step:.2f}\n")
            f.write(f"# Start Time: {self.cfg.start_time}\n")
            f.write(f"# End Time: {self.cfg.end_time}\n")
            f.write("#\n")

    def write_trades(self, trades: list[ClosedTrade]) -> None:
        if not trades:
            return
        import csv

        fieldnames = [
            "Symbol",
            "Date",
            "EntryTime",
            "ExitTime",
            "EntryPrice",
            "ExitPrice",
            "Shares",
            "GrossPnL",
            "Commission",
            "NetPnL",
            "MacroState",
            "MicroConditions",
            "ExitReason",
        ]
        mode = "a" if self._header_written else "a"
        with open(self.csv_path, mode, encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not self._header_written:
                writer.writeheader()
                self._header_written = True
            for t in trades:
                writer.writerow(
                    {
                        "Symbol": t.symbol,
                        "Date": t.date,
                        "EntryTime": t.entry_time.isoformat(),
                        "ExitTime": t.exit_time.isoformat(),
                        "EntryPrice": f"{t.entry_price:.4f}",
                        "ExitPrice": f"{t.exit_price:.4f}",
                        "Shares": t.shares,
                        "GrossPnL": f"{t.gross_pnl:.2f}",
                        "Commission": f"{t.commission:.2f}",
                        "NetPnL": f"{t.net_pnl:.2f}",
                        "MacroState": t.macro_state,
                        "MicroConditions": t.micro_conditions,
                        "ExitReason": t.exit_reason,
                    }
                )

    def write_summary(self, summary: dict[str, Any]) -> None:
        with open(self.csv_path, "a", encoding="utf-8") as f:
            f.write("#\n# Summary\n")
            for k, v in summary.items():
                f.write(f"# {k}: {v}\n")
