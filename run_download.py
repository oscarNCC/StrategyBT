"""
StrategyBT Databento tick / level-2 downloader.

Usage:
    python StrategyBT/run_download.py
    python StrategyBT/run_download.py --symbol BNAI --date 2026-02-05
    python StrategyBT/run_download.py --symbol BNAI --date 2026-02-05 --force
    python StrategyBT/run_download.py --trade-history RealTradeRecord/TradeHistory20260615100902.csv
    python StrategyBT/run_download.py --symbol RGTZ --date 2026-06-12 --schema mbp-10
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

import pandas as pd

from StrategyBT.api.real_trade_parser import parse_real_trade_csv
from StrategyBT.config.paths import REAL_TRADES_DIR
from StrategyBT.data.tick_loader import _ny_time_range_to_utc
from StrategyBT.downloader.config import L2_SCHEMAS, build_download_config
from StrategyBT.downloader.fetch import fetch_trades
from StrategyBT.downloader.fetch_l2 import fetch_l2
from StrategyBT.downloader.symbols import load_symbol_dates
from StrategyBT.downloader.writer import (
    l2_output_path,
    tick_output_path,
    write_l2_csv,
    write_tick_csv,
)


def _ticks_in_et_window(
    df: pd.DataFrame,
    date: str,
    start_time: str,
    end_time: str,
) -> int:
    if df.empty:
        return 0
    start_utc, end_utc = _ny_time_range_to_utc(date, start_time, end_time)
    ts = pd.to_datetime(df["ts_event"], unit="s", utc=True)
    return int(((ts >= start_utc) & (ts <= end_utc)).sum())


def _load_jobs_from_trade_history(path: Path) -> list[tuple[str, str]]:
    fills = parse_real_trade_csv(path)
    seen: set[tuple[str, str]] = set()
    jobs: list[tuple[str, str]] = []
    for fl in fills:
        key = (fl.symbol, fl.trade_date)
        if key in seen:
            continue
        seen.add(key)
        jobs.append(key)
    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description="Download Databento data into StrategyBT CSVs")
    ap.add_argument("--symbol", help="Single symbol (optional)")
    ap.add_argument("--date", help="Date YYYY-MM-DD (optional, use with --symbol)")
    ap.add_argument("--start", default=None, help="ET start HH:MM (default 06:00)")
    ap.add_argument("--end", default=None, help="ET end HH:MM (default 10:00)")
    ap.add_argument("--dataset", default=None, help="Databento dataset (default XNAS.ITCH)")
    ap.add_argument(
        "--schema",
        default=None,
        help="Databento schema (default trades; use mbp-10 for Level 2)",
    )
    ap.add_argument(
        "--trade-history",
        default=None,
        help="TradeHistory CSV path; derive symbol/date jobs from executed trades",
    )
    ap.add_argument("--force", action="store_true", help="Overwrite existing files")
    ap.add_argument("--no-skip-existing", action="store_true", help="Download even if file exists")
    args = ap.parse_args()

    if (args.symbol is None) ^ (args.date is None):
        if args.trade_history is None:
            print("Both --symbol and --date are required for a single download.")
            sys.exit(1)

    cfg = build_download_config(
        dataset=args.dataset,
        schema=args.schema,
        start_time=args.start,
        end_time=args.end,
        skip_existing=not args.no_skip_existing,
    )

    is_l2 = cfg.is_level2

    # Resolve the job list.
    if args.trade_history:
        th_path = Path(args.trade_history)
        if not th_path.is_absolute():
            th_path = _REPO_ROOT / args.trade_history.strip("/")
        if not th_path.exists():
            print(f"Trade history file not found: {th_path}")
            sys.exit(1)
        jobs = _load_jobs_from_trade_history(th_path)
    else:
        try:
            jobs = load_symbol_dates(cfg.symbols_csv, symbol=args.symbol, date=args.date)
        except (FileNotFoundError, ValueError) as exc:
            print(exc)
            sys.exit(1)

    if not jobs:
        print("No symbol/date pairs to download.")
        sys.exit(1)

    kind = "L2(MBP-%d)" % cfg.levels if is_l2 else "trades"
    print(f"Databento download: {len(jobs)} job(s) [{kind}]")
    print(f"Dataset={cfg.dataset} schema={cfg.schema} window={cfg.start_time}-{cfg.end_time} ET\n")

    ok = 0
    skipped = 0
    empty = 0
    failed = 0

    for symbol, date in jobs:
        out_path = l2_output_path(cfg, symbol, date) if is_l2 else tick_output_path(cfg, symbol, date)
        if out_path.exists() and cfg.skip_existing and not args.force:
            print(f"  SKIP {symbol} {date} (exists: {out_path.name})")
            skipped += 1
            continue

        try:
            df = fetch_l2(cfg, symbol, date) if is_l2 else fetch_trades(cfg, symbol, date)
        except Exception as exc:
            print(f"  FAIL {symbol} {date}: {exc}")
            failed += 1
            continue

        if df.empty:
            print(f"  WARN {symbol} {date}: no {kind} returned")
            empty += 1
            continue

        if not is_l2:
            in_window = _ticks_in_et_window(df, date, cfg.start_time, cfg.end_time)
            if in_window == 0:
                print(
                    f"  WARN {symbol} {date}: {len(df)} ticks but none in "
                    f"ET {cfg.start_time}-{cfg.end_time} (bad timezone?)"
                )
                empty += 1
                continue

        written = (
            write_l2_csv(cfg, symbol, date, df, force=args.force)
            if is_l2
            else write_tick_csv(cfg, symbol, date, df, force=args.force)
        )
        if written is None:
            print(f"  SKIP {symbol} {date} (exists)")
            skipped += 1
        else:
            count = len(df)
            print(f"  OK   {symbol} {date}: {count} {kind} rows -> {written.name}")
            ok += 1

    print(f"\nDone. ok={ok} skipped={skipped} empty={empty} failed={failed}")


if __name__ == "__main__":
    main()
