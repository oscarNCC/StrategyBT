from __future__ import annotations

from pathlib import Path

from StrategyBT.config.paths import REPO_ROOT


def load_env_file(env_path: Path | None = None) -> None:
    """Load KEY=VALUE pairs from .env into os.environ (does not override existing vars)."""
    path = env_path or (REPO_ROOT / ".env")
    if not path.exists():
        return

    from dotenv import load_dotenv

    load_dotenv(path, override=False)
