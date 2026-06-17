"""Launch StrategyBT API from the repo root."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent
_WORKSPACE_ROOT = _REPO_ROOT.parent
if str(_WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(_WORKSPACE_ROOT))

from StrategyBT.config.env import load_env_file

load_env_file()

from StrategyBT.api.main import app  # noqa: E402

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "run_server:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        reload_dirs=[str(_REPO_ROOT)],
    )
