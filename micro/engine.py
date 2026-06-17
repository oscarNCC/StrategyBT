from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional

from StrategyBT.micro.indicators import IndicatorRow
from StrategyBT.micro.l2_stub import evaluate_l2
from StrategyBT.micro.operators import Operator, compare


@dataclass
class MicroRule:
    """Single micro condition definition."""

    kind: Literal["bool", "compare", "range_pct", "l2"] = "compare"
    # bool kind (e.g. MACD)
    target: Optional[str] = None
    expected: Optional[bool] = None
    # compare kind
    operator: Optional[Operator] = None
    threshold: Optional[float] = None
    reference: Optional[str] = None
    # range_pct kind (price vs VWAP percentage band)
    tolerance: Optional[float] = None
    # l2 kind
    l2_config: Optional[dict[str, Any]] = None


@dataclass
class MicroResult:
    conditions: dict[str, bool] = field(default_factory=dict)
    all_passed: bool = False


class MicroEngine:
    def __init__(self, rules: dict[str, MicroRule]) -> None:
        self.rules = rules

    def evaluate(self, row: IndicatorRow, l2_snapshot: Any = None) -> MicroResult:
        conditions: dict[str, bool] = {}
        for name, rule in self.rules.items():
            conditions[name] = self._eval_rule(rule, row, l2_snapshot)
        all_passed = all(conditions.values()) if conditions else True
        return MicroResult(conditions=conditions, all_passed=all_passed)

    def _resolve(self, row: IndicatorRow, key: Optional[str]) -> Optional[float]:
        if key is None:
            return None
        if key == "price":
            return row.price
        if key == "volume":
            return row.volume
        val = getattr(row, key, None)
        if isinstance(val, bool):
            return None
        return float(val) if val is not None else None

    def _eval_rule(self, rule: MicroRule, row: IndicatorRow, l2_snapshot: Any) -> bool:
        if rule.kind == "l2":
            return evaluate_l2(rule.l2_config, l2_snapshot)

        if rule.kind == "bool":
            if rule.target == "MACD_bullish" or rule.target == "MACD":
                actual = row.MACD_bullish
                if actual is None:
                    return False
                expected = rule.expected if rule.expected is not None else True
                return actual == expected
            if rule.target:
                val = getattr(row, rule.target, None)
                if isinstance(val, bool):
                    expected = rule.expected if rule.expected is not None else True
                    return val == expected
            return False

        if rule.kind == "range_pct":
            left = self._resolve(row, rule.target or "price")
            ref = self._resolve(row, rule.reference or "VWAP")
            if left is None or ref is None or ref == 0:
                return False
            pct_diff = abs(left - ref) / abs(ref)
            tol = float(rule.tolerance or 0.001)
            return pct_diff <= tol

        # compare
        left = self._resolve(row, rule.target)
        if rule.reference is not None:
            right = self._resolve(row, rule.reference)
        else:
            right = rule.threshold
        if left is None or right is None or rule.operator is None:
            return False
        tol = float(rule.tolerance or 0.0)
        return compare(left, rule.operator, right, tolerance=tol)
