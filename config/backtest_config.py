from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from StrategyBT.config.defaults import default_micro_rules
from StrategyBT.config.macro_config import MacroConfig
from StrategyBT.micro.engine import MicroRule


@dataclass
class StrategyBTConfig:
    project_root: Path | None = None
    start_time: str = "06:00"
    end_time: str = "10:00"
    initial_equity: float = 10_000.0
    fixed_dollar_amount: float = 200.0
    stop_loss_offset: float = 0.07
    trail_step: float = 0.10
    trail_start_offset: float = 0.10
    force_flat_at_end: bool = False
    verbose: bool = False
    macro: MacroConfig = field(default_factory=MacroConfig)
    micro: dict[str, MicroRule] = field(default_factory=default_micro_rules)
    bar_interval_seconds: int = 60

    def resolve_project_root(self, default: Path) -> Path:
        return self.project_root if self.project_root is not None else default


def build_config() -> StrategyBTConfig:
    return StrategyBTConfig()


def build_config_from_request(data: dict | None) -> StrategyBTConfig:
    from StrategyBT.config.config_builder import build_config_from_dict

    return build_config_from_dict(data)
