from __future__ import annotations

from typing import Any

# Dot-path -> multiply by 100 for UI (5 means 5%)
PERCENT_PATHS: tuple[str, ...] = (
    "macro.bull_flag.impulse_min_pct",
    "macro.bull_flag.pullback_max_retrace_frac",
    "macro.bull_flag.pullback_small_body_max_pct_of_range",
    "macro.bull_flag.pullback_decreasing_tolerance",
    "macro.bull_flag.support_tolerance_pct",
    "macro.bull_flag.volume_contraction_pct",
    "micro.rules.Price_vs_VWAP.tolerance",
)

# UI integer 1 = 0.1% = 0.001
PERMILLE_PATHS: tuple[str, ...] = (
    "macro.hod_breakout.min_breakout_pct",
)


def _get_path(obj: dict[str, Any], path: str) -> Any:
    cur: Any = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _set_path(obj: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    cur = obj
    for part in parts[:-1]:
        if part not in cur or not isinstance(cur[part], dict):
            cur[part] = {}
        cur = cur[part]
    cur[parts[-1]] = value


def _to_display_value(path: str, value: Any) -> Any:
    if value is None:
        return value
    if path in PERMILLE_PATHS:
        return max(0, int(round(float(value) * 1000)))
    if path in PERCENT_PATHS:
        return max(0, int(round(float(value) * 100)))
    return value


def _from_display_value(path: str, value: Any) -> Any:
    if value is None:
        return value
    if path in PERMILLE_PATHS:
        return float(value) / 1000.0
    if path in PERCENT_PATHS:
        return float(value) / 100.0
    return value


def values_for_display(values: dict[str, Any]) -> dict[str, Any]:
    import copy

    out = copy.deepcopy(values)
    for path in set(PERCENT_PATHS) | set(PERMILLE_PATHS):
        raw = _get_path(out, path)
        if raw is not None:
            _set_path(out, path, _to_display_value(path, raw))
    return out


def values_from_display(values: dict[str, Any]) -> dict[str, Any]:
    import copy

    out = copy.deepcopy(values)
    for path in set(PERCENT_PATHS) | set(PERMILLE_PATHS):
        raw = _get_path(out, path)
        if raw is not None:
            _set_path(out, path, _from_display_value(path, raw))
    return out
