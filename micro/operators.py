from __future__ import annotations

from enum import Enum
from typing import Union

Number = Union[int, float]


class Operator(str, Enum):
    GREATER = "GREATER"
    LOWER = "LOWER"
    RANGE = "RANGE"
    EQUAL = "EQUAL"


def compare(
    left: Number,
    op: Operator,
    right: Number,
    tolerance: float = 0.0,
) -> bool:
    left_f = float(left)
    right_f = float(right)
    tol = abs(float(tolerance))

    if op == Operator.GREATER:
        return left_f > right_f
    if op == Operator.LOWER:
        return left_f < right_f
    if op == Operator.EQUAL:
        return abs(left_f - right_f) <= tol
    if op == Operator.RANGE:
        return abs(left_f - right_f) <= tol
    raise ValueError(f"Unknown operator: {op}")
