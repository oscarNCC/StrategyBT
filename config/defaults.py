from __future__ import annotations

from StrategyBT.config.micro_config import build_micro_rules, default_micro_config
from StrategyBT.micro.engine import MicroRule


def default_micro_rules() -> dict[str, MicroRule]:
    """Default micro filter rules (relaxed for v1 smoke tests)."""
    return build_micro_rules(default_micro_config())
