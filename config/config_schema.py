from __future__ import annotations

from typing import Any


def config_field_metadata() -> dict[str, Any]:
    """Field metadata for dynamic UI rendering."""
    return {
        "macro": {
            "bull_flag": {
                "enabled": {"type": "bool", "label": "Enable Bull-Flag", "group": "General"},
                "entry_mode": {
                    "type": "enum",
                    "label": "Entry Mode",
                    "group": "General",
                    "options": ["PULLBACK_COMPLETE", "PULLBACK", "BREAKOUT", "BOTH"],
                },
                "entry_priority": {
                    "type": "enum",
                    "label": "Entry Priority (BOTH mode)",
                    "group": "General",
                    "options": ["PULLBACK_FIRST", "BREAKOUT_FIRST"],
                },
                "impulse_min_pct": {"type": "percent", "label": "Impulse Min %", "group": "Pattern", "min": 0, "max": 100, "step": 1},
                "impulse_max_bars": {"type": "int", "label": "Impulse Max Bars", "group": "Pattern", "min": 1, "max": 10},
                "require_all_green_in_impulse": {"type": "bool", "label": "Require All Green Impulse", "group": "Pattern"},
                "min_pullback_bars": {"type": "int", "label": "Min Pullback Bars", "group": "Pattern", "min": 1, "max": 10},
                "max_pullback_bars": {"type": "int", "label": "Max Pullback Bars", "group": "Pattern", "min": 1, "max": 20},
                "pullback_max_retrace_frac": {"type": "percent", "label": "Max Retrace % (Fib≈62)", "group": "Pattern", "min": 0, "max": 100, "step": 1},
                "pullback_small_body_max_pct_of_range": {"type": "percent", "label": "Small Body Max % Range", "group": "Pattern", "min": 0, "max": 100, "step": 1},
                "require_support_ema_or_vwap": {"type": "bool", "label": "Require EMA9/VWAP Support", "group": "Optional Filters"},
                "support_tolerance_pct": {"type": "percent", "label": "Support Tolerance %", "group": "Optional Filters", "min": 0, "max": 100, "step": 1},
                "require_volume_contraction": {"type": "bool", "label": "Require Volume Contraction", "group": "Optional Filters"},
                "volume_contraction_pct": {"type": "percent", "label": "Volume Contraction %", "group": "Optional Filters", "min": 0, "max": 100, "step": 1},
                "use_volume_filter": {"type": "bool", "label": "Use Volume Filter (Legacy)", "group": "Legacy Volume"},
                "impulse_min_avg_volume_abs": {"type": "int", "label": "Impulse Min Avg Volume", "group": "Legacy Volume", "min": 0, "step": 1},
                "pullback_require_decreasing_volume": {"type": "bool", "label": "Pullback Decreasing Volume", "group": "Legacy Volume"},
                "pullback_decreasing_tolerance": {"type": "percent", "label": "Volume Decrease Tolerance %", "group": "Legacy Volume", "min": 0, "max": 100, "step": 1},
                "volume_avg_window": {"type": "int", "label": "Volume Avg Window", "group": "Legacy Volume", "min": 5, "max": 100},
                "allow_intrabar_entry": {"type": "bool", "label": "Allow Intrabar Entry", "group": "Pattern"},
                "invalidate_below_impulse_low": {"type": "bool", "label": "Invalidate Below Impulse Low", "group": "Pattern"},
                "require_green_trigger_candle": {"type": "bool", "label": "Require Green Trigger Candle", "group": "Legacy Entry"},
                "pullback_entry_offset": {"type": "float", "label": "Pullback Entry Offset ($)", "group": "Legacy Entry", "min": 0, "step": 1},
                "flag_zone_offset": {"type": "float", "label": "Flag Zone Offset ($)", "group": "Legacy Entry", "min": 0, "step": 1},
                "require_close_above_zone": {"type": "bool", "label": "Require Close Above Zone", "group": "Legacy Entry"},
            },
            "hod_breakout": {
                "min_breakout_pct": {"type": "permille", "label": "Min Breakout (‰, 1=0.1%)", "group": "HOD Breakout", "min": 0, "max": 100, "step": 1},
                "allow_intrabar_entry": {"type": "bool", "label": "Allow Intrabar Entry", "group": "HOD Breakout"},
                "cooldown_bars": {"type": "int", "label": "Cooldown Bars", "group": "HOD Breakout", "min": 0, "max": 20},
                "require_volume_confirmation": {"type": "bool", "label": "Require Volume Confirmation", "group": "HOD Breakout"},
                "volume_multiplier": {"type": "float", "label": "Volume Multiplier", "group": "HOD Breakout", "min": 0, "step": 1},
                "volume_lookback_bars": {"type": "int", "label": "Volume Lookback Bars", "group": "HOD Breakout", "min": 1, "max": 50},
                "invalidate_below_breakout": {"type": "bool", "label": "Invalidate Below Breakout", "group": "HOD Breakout"},
            },
            "enabled_hod_breakout": {"type": "bool", "label": "Enable HOD Breakout", "group": "HOD Breakout"},
            "priority": {
                "type": "enum",
                "label": "Macro Priority",
                "group": "General",
                "options": ["BULL_FLAG_FIRST", "HOD_BREAKOUT_FIRST"],
            },
            "max_active_bars": {"type": "int", "label": "Max Active Bars", "group": "General", "min": 1, "max": 200},
        },
        "micro": {
            "rules": {
                "MACD": {
                    "enabled": {"type": "bool", "label": "Enable MACD"},
                    "expected": {"type": "bool", "label": "MACD Bullish Expected"},
                },
                "EMA_Slope": {
                    "enabled": {"type": "bool", "label": "Enable EMA Slope"},
                    "threshold": {
                        "type": "float",
                        "label": "EMA Slope Threshold ($/s)",
                        "step": 0.001,
                        "min": 0,
                    },
                    "operator": {"type": "enum", "label": "Operator", "options": ["GREATER", "LOWER", "EQUAL", "RANGE"]},
                },
                "Price_vs_VWAP": {
                    "enabled": {"type": "bool", "label": "Enable Price vs VWAP"},
                    "tolerance": {"type": "percent", "label": "VWAP Tolerance %", "min": 0, "max": 100, "step": 1},
                },
                "Volume": {
                    "enabled": {"type": "bool", "label": "Enable Volume"},
                    "operator": {"type": "enum", "label": "Operator", "options": ["GREATER", "LOWER", "EQUAL", "RANGE"]},
                },
                "L2": {
                    "enabled": {"type": "bool", "label": "Enable L2 (stub)"},
                },
            }
        },
        "position": {
            "start_time": {"type": "string", "label": "Start Time (ET)", "group": "Session"},
            "end_time": {"type": "string", "label": "End Time (ET)", "group": "Session"},
            "initial_equity": {"type": "int", "label": "Initial Equity", "group": "Risk", "min": 0, "step": 1},
            "fixed_dollar_amount": {"type": "int", "label": "Fixed Dollar Amount", "group": "Risk", "min": 0, "step": 1},
            "stop_loss_offset": {"type": "float", "label": "Stop Loss Offset ($)", "group": "Risk", "min": 0, "step": 1},
            "trail_step": {"type": "float", "label": "Trail Step ($)", "group": "Risk", "min": 0, "step": 1},
            "trail_start_offset": {"type": "float", "label": "Trail Start Offset ($)", "group": "Risk", "min": 0, "step": 1},
            "force_flat_at_end": {"type": "bool", "label": "Force Flat at End", "group": "Session"},
            "bar_interval_seconds": {"type": "int", "label": "Bar Interval (sec)", "group": "Session", "min": 1, "max": 300},
        },
    }
