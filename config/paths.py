from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = REPO_ROOT.parent
TICKS_DIR = REPO_ROOT / "data" / "Layer1" / "Ticks"
L2_DIR = REPO_ROOT / "data" / "Layer1" / "Level2"
RECORDS_DIR = REPO_ROOT / "records"
REAL_TRADES_DIR = REPO_ROOT / "RealTradeRecord"


def ensure_workspace_on_path() -> None:
    root = str(WORKSPACE_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)
