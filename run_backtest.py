"""
StrategyBT CLI entry point.

Usage:
    python StrategyBT/run_backtest.py --symbol BCDA --date 2025-09-18
    python StrategyBT/run_backtest.py --limit 5
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent
_WORKSPACE_ROOT = _REPO_ROOT.parent
if str(_WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(_WORKSPACE_ROOT))

from StrategyBT.config.env import load_env_file

load_env_file()

from StrategyBT.config.backtest_config import build_config
from StrategyBT.data.tick_loader import TickDataLoader
from StrategyBT.engine.recorder import TradeRecorder
from StrategyBT.engine.replay import TickReplayEngine


def main() -> None:
    ap = argparse.ArgumentParser(description="StrategyBT simplified backtest")
    ap.add_argument("--symbol", help="Single symbol")
    ap.add_argument("--date", help="Date YYYY-MM-DD")
    ap.add_argument("--start", default=None, help="ET start HH:MM")
    ap.add_argument("--end", default=None, help="ET end HH:MM")
    ap.add_argument("--limit", type=int, default=0, help="Batch: first N tick files (0=all)")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    cfg = build_config()
    if args.start:
        cfg.start_time = args.start
    if args.end:
        cfg.end_time = args.end
    if args.verbose:
        cfg.verbose = True

    ticks_dir = _REPO_ROOT / "data" / "Layer1" / "Ticks"
    loader = TickDataLoader(ticks_dir, project_root=_REPO_ROOT)
    records_dir = Path(__file__).resolve().parent / "records"
    recorder = TradeRecorder(records_dir, cfg)
    recorder.write_config_header()

    engine = TickReplayEngine(cfg)
    all_trades = []
    running_equity = cfg.initial_equity

    if args.symbol and args.date:
        jobs = [(args.symbol.upper(), args.date)]
        tick_path = loader.find_tick_file(args.symbol, args.date, cfg.start_time, cfg.end_time)
        if tick_path is None:
            print(f"Tick file not found for {args.symbol} {args.date}")
            sys.exit(1)
        job_paths = {f"{args.symbol.upper()}_{args.date}": tick_path}
    else:
        files = loader.iter_tick_files()
        if args.limit and args.limit > 0:
            files = files[: args.limit]
        if not files:
            print(f"No tick files in {ticks_dir}")
            sys.exit(1)
        jobs = [(sym, dt) for sym, dt, _ in files]
        job_paths = {f"{sym}_{dt}": path for sym, dt, path in files}

    print(f"StrategyBT backtest: {len(jobs)} job(s)")
    print(f"Output: {recorder.csv_path}\n")

    for symbol, date in jobs:
        tick_path = job_paths[f"{symbol}_{date}"]
        if cfg.verbose:
            print(f"Running {symbol} {date} ...")
        engine = TickReplayEngine(cfg)
        engine.position.equity = running_equity
        result = engine.run(symbol, date, tick_path)
        running_equity = result.final_equity
        recorder.write_trades(result.trades)
        all_trades.extend(result.trades)
        print(
            f"  {symbol} {date}: ticks={result.ticks_processed} "
            f"entries={result.entry_signals} trades={len(result.trades)} "
            f"equity=${result.final_equity:.2f}"
        )

    total_pnl = sum(t.net_pnl for t in all_trades)
    recorder.write_summary(
        {
            "TotalTrades": len(all_trades),
            "TotalNetPnL": f"${total_pnl:.2f}",
            "FinalEquity": f"${running_equity:.2f}",
        }
    )
    print(f"\nDone. Trades={len(all_trades)} NetPnL=${total_pnl:.2f} Equity=${running_equity:.2f}")
    print(f"Results: {recorder.csv_path}")


if __name__ == "__main__":
    main()
