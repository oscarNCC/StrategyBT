from __future__ import annotations

from typing import Any, Optional


def evaluate_l2(config: Optional[dict[str, Any]] = None, snapshot: Any = None) -> bool:
    """
    Level 2 order book placeholder.
    Returns True when config is None (disabled). Future: bid/ask imbalance from mbp-10.
    """
    if config is None:
        return True
    return True
