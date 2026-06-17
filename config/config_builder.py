from __future__ import annotations

from dataclasses import fields, is_dataclass
from enum import Enum
from typing import Any, TypeVar

from StrategyBT.config.backtest_config import StrategyBTConfig, build_config
from StrategyBT.config.macro_config import (
    BreakoutConfig,
    BullFlagConfig,
    MacroConfig,
    MacroPriority,
)
from StrategyBT.config.config_display import values_for_display, values_from_display
from StrategyBT.config.micro_config import build_micro_rules, default_micro_config

T = TypeVar("T")


def _coerce_value(field_type: type, value: Any) -> Any:
    if isinstance(value, field_type):
        return value
    if isinstance(field_type, type) and issubclass(field_type, Enum) and isinstance(value, str):
        return field_type(value)
    return value


def _merge_dataclass(cls: type[T], base: T, overrides: dict[str, Any]) -> T:
    data = {f.name: getattr(base, f.name) for f in fields(base)}
    field_types = {f.name: f.type for f in fields(base)}
    for key, value in overrides.items():
        if key not in data:
            continue
        raw_type = field_types[key]
        field_type = raw_type if isinstance(raw_type, type) else type(data[key])
        if is_dataclass(field_type) and isinstance(value, dict):
            data[key] = _merge_dataclass(field_type, data[key], value)
        else:
            data[key] = _coerce_value(field_type, value)
    return cls(**data)


def macro_config_to_dict(cfg: MacroConfig) -> dict[str, Any]:
    def _bf(bf: BullFlagConfig) -> dict[str, Any]:
        return {
            "enabled": bf.enabled,
            "entry_mode": bf.entry_mode.value,
            "entry_priority": bf.entry_priority.value,
            "impulse_min_pct": bf.impulse_min_pct,
            "impulse_max_bars": bf.impulse_max_bars,
            "require_all_green_in_impulse": bf.require_all_green_in_impulse,
            "min_pullback_bars": bf.min_pullback_bars,
            "max_pullback_bars": bf.max_pullback_bars,
            "pullback_max_retrace_frac": bf.pullback_max_retrace_frac,
            "pullback_small_body_max_pct_of_range": bf.pullback_small_body_max_pct_of_range,
            "require_support_ema_or_vwap": bf.require_support_ema_or_vwap,
            "support_tolerance_pct": bf.support_tolerance_pct,
            "require_volume_contraction": bf.require_volume_contraction,
            "volume_contraction_pct": bf.volume_contraction_pct,
            "use_volume_filter": bf.use_volume_filter,
            "impulse_min_avg_volume_abs": bf.impulse_min_avg_volume_abs,
            "pullback_require_decreasing_volume": bf.pullback_require_decreasing_volume,
            "pullback_decreasing_tolerance": bf.pullback_decreasing_tolerance,
            "volume_avg_window": bf.volume_avg_window,
            "allow_intrabar_entry": bf.allow_intrabar_entry,
            "invalidate_below_impulse_low": bf.invalidate_below_impulse_low,
            "require_green_trigger_candle": bf.require_green_trigger_candle,
            "pullback_entry_offset": bf.pullback_entry_offset,
            "flag_zone_offset": bf.flag_zone_offset,
            "require_close_above_zone": bf.require_close_above_zone,
        }

    def _hod(hod: BreakoutConfig) -> dict[str, Any]:
        return {
            "min_breakout_pct": hod.min_breakout_pct,
            "allow_intrabar_entry": hod.allow_intrabar_entry,
            "cooldown_bars": hod.cooldown_bars,
            "require_volume_confirmation": hod.require_volume_confirmation,
            "volume_multiplier": hod.volume_multiplier,
            "volume_lookback_bars": hod.volume_lookback_bars,
            "invalidate_below_breakout": hod.invalidate_below_breakout,
        }

    return {
        "bull_flag": _bf(cfg.bull_flag),
        "hod_breakout": _hod(cfg.hod_breakout),
        "enabled_hod_breakout": cfg.enabled_hod_breakout,
        "priority": cfg.priority.value,
        "max_active_bars": cfg.max_active_bars,
    }


def position_config_to_dict(cfg: StrategyBTConfig) -> dict[str, Any]:
    return {
        "start_time": cfg.start_time,
        "end_time": cfg.end_time,
        "initial_equity": cfg.initial_equity,
        "fixed_dollar_amount": cfg.fixed_dollar_amount,
        "stop_loss_offset": cfg.stop_loss_offset,
        "trail_step": cfg.trail_step,
        "trail_start_offset": cfg.trail_start_offset,
        "force_flat_at_end": cfg.force_flat_at_end,
        "bar_interval_seconds": cfg.bar_interval_seconds,
    }


def build_config_from_dict(data: dict[str, Any] | None = None) -> StrategyBTConfig:
    cfg = build_config()
    if not data:
        return cfg

    data = values_from_display(data)

    if position := data.get("position"):
        for key in (
            "start_time",
            "end_time",
            "initial_equity",
            "fixed_dollar_amount",
            "stop_loss_offset",
            "trail_step",
            "trail_start_offset",
            "force_flat_at_end",
            "bar_interval_seconds",
        ):
            if key in position:
                setattr(cfg, key, position[key])

    if macro := data.get("macro"):
        cfg.macro = _merge_dataclass(MacroConfig, cfg.macro, macro)

    if micro := data.get("micro"):
        cfg.micro = build_micro_rules(micro)

    return cfg


def full_config_defaults() -> dict[str, Any]:
    from StrategyBT.config.micro_config import default_micro_config, micro_config_to_dict

    cfg = build_config()
    raw = {
        "macro": macro_config_to_dict(cfg.macro),
        "micro": micro_config_to_dict(default_micro_config()),
        "position": position_config_to_dict(cfg),
    }
    return values_for_display(raw)
