from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from StrategyBT.micro.engine import MicroRule
from StrategyBT.micro.operators import Operator


@dataclass
class MicroRuleConfig:
    enabled: bool = False
    kind: str = "compare"
    expected: Optional[bool] = True
    operator: str = "GREATER"
    threshold: Optional[float] = None
    reference: Optional[str] = None
    tolerance: Optional[float] = None


@dataclass
class MicroConfig:
    rules: dict[str, MicroRuleConfig] = field(default_factory=dict)


def default_micro_config() -> MicroConfig:
    return MicroConfig(
        rules={
            "MACD": MicroRuleConfig(enabled=False, kind="bool", expected=True),
            "EMA_Slope": MicroRuleConfig(
                enabled=False,
                kind="compare",
                operator="GREATER",
                threshold=0.0,
            ),
            "Price_vs_VWAP": MicroRuleConfig(
                enabled=False,
                kind="range_pct",
                tolerance=0.05,
            ),
            "Volume": MicroRuleConfig(
                enabled=False,
                kind="compare",
                operator="GREATER",
                reference="VOL_MA_20",
            ),
            "L2": MicroRuleConfig(enabled=False, kind="l2"),
        }
    )


def build_micro_rules(micro: MicroConfig | dict[str, Any] | None = None) -> dict[str, MicroRule]:
    base = default_micro_config()
    if micro is None:
        micro = base
    elif isinstance(micro, dict):
        micro = _micro_from_dict(micro, base)

    rules: dict[str, MicroRule] = {}
    for name, rc in micro.rules.items():
        if not rc.enabled:
            continue
        if name == "MACD":
            rules[name] = MicroRule(
                kind="bool",
                target="MACD_bullish",
                expected=rc.expected if rc.expected is not None else True,
            )
        elif name == "EMA_Slope":
            rules[name] = MicroRule(
                kind="compare",
                target="EMA_9_slope",
                operator=Operator(rc.operator),
                threshold=rc.threshold if rc.threshold is not None else 0.0,
            )
        elif name == "Price_vs_VWAP":
            rules[name] = MicroRule(
                kind="range_pct",
                target="price",
                reference="VWAP",
                tolerance=rc.tolerance if rc.tolerance is not None else 0.05,
            )
        elif name == "Volume":
            rules[name] = MicroRule(
                kind="compare",
                target="volume",
                operator=Operator(rc.operator),
                reference=rc.reference or "VOL_MA_20",
            )
        elif name == "L2":
            rules[name] = MicroRule(kind="l2", l2_config=None)
    return rules


def _micro_from_dict(data: dict[str, Any], base: MicroConfig) -> MicroConfig:
    rules_data = data.get("rules", data)
    merged = {
        name: MicroRuleConfig(**{**vars(rc), **rules_data.get(name, {})})
        for name, rc in base.rules.items()
    }
    for name, raw in rules_data.items():
        if name not in merged and isinstance(raw, dict):
            merged[name] = MicroRuleConfig(**raw)
    return MicroConfig(rules=merged)


def micro_config_to_dict(micro: MicroConfig) -> dict[str, Any]:
    return {
        "rules": {
            name: {
                "enabled": rc.enabled,
                "kind": rc.kind,
                **({"expected": rc.expected} if rc.expected is not None else {}),
                **({"operator": rc.operator} if rc.operator else {}),
                **({"threshold": rc.threshold} if rc.threshold is not None else {}),
                **({"reference": rc.reference} if rc.reference else {}),
                **({"tolerance": rc.tolerance} if rc.tolerance is not None else {}),
            }
            for name, rc in micro.rules.items()
        }
    }
