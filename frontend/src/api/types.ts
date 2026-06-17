export interface BarPoint {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
  ema_9?: number;
  vwap?: number;
  macd?: number;
  macd_signal?: number;
  macd_hist?: number;
  vol_ma?: number;
}

export interface ChartMarker {
  time: number;
  position: "aboveBar" | "belowBar" | "inBar";
  color: string;
  shape: "arrowUp" | "arrowDown" | "circle" | "square";
  text: string;
}

export interface TradeRecord {
  symbol: string;
  date: string;
  entry_time: string;
  exit_time: string;
  entry_price: number;
  exit_price: number;
  shares: number;
  gross_pnl: number;
  commission: number;
  net_pnl: number;
  macro_state: string;
  micro_conditions: string;
  exit_reason: string;
}

export interface ChartResponse {
  symbol: string;
  date: string;
  record_id?: string;
  bars: BarPoint[];
  markers: ChartMarker[];
  trades: TradeRecord[];
  config: Record<string, unknown>;
}

export interface BacktestRunResponse {
  record_id: string;
  symbol: string;
  date: string;
  trades: TradeRecord[];
  chart: ChartResponse;
  ticks_processed: number;
  entry_signals: number;
  final_equity: number;
}

export interface RecordInfo {
  record_id: string;
  filename: string;
  modified_at: string;
  trade_count: number;
}

export interface SymbolDateItem {
  symbol: string;
  date: string;
}

export interface RealTrade {
  symbol: string;
  trade_date: string;
  entry_time: string;
  exit_time: string;
  entry_price: number;
  exit_price: number;
  shares: number;
  gross_pnl: number;
  net_pnl: number;
  side: string;
}

export interface Level2Snapshot {
  timestamp: number;
  bids: [number, number][];
  asks: [number, number][];
}

export interface ReviewSnapshot {
  symbol: string;
  trade_date: string;
  trade_file?: string;
  trades: RealTrade[];
  bars_10s: BarPoint[];
  bars_1m: BarPoint[];
  level2: Record<string, Level2Snapshot>;
  has_level2: boolean;
  missing_tick_file: boolean;
}

export interface FieldMeta {
  type: "bool" | "int" | "float" | "string" | "enum" | "percent" | "permille";
  label: string;
  group?: string;
  options?: string[];
  min?: number;
  max?: number;
  step?: number;
}

export interface BullFlagConfig {
  enabled: boolean;
  entry_mode: string;
  entry_priority: string;
  impulse_min_pct: number;
  impulse_max_bars: number;
  require_all_green_in_impulse: boolean;
  max_pullback_bars: number;
  pullback_max_retrace_frac: number;
  pullback_small_body_max_pct_of_range: number;
  use_volume_filter: boolean;
  impulse_min_avg_volume_abs: number;
  pullback_require_decreasing_volume: boolean;
  pullback_decreasing_tolerance: number;
  volume_avg_window: number;
  allow_intrabar_entry: boolean;
  invalidate_below_impulse_low: boolean;
  require_green_trigger_candle: boolean;
  pullback_entry_offset: number;
  flag_zone_offset: number;
  require_close_above_zone: boolean;
}

export interface HodBreakoutConfig {
  min_breakout_pct: number;
  allow_intrabar_entry: boolean;
  cooldown_bars: number;
  require_volume_confirmation: boolean;
  volume_multiplier: number;
  volume_lookback_bars: number;
  invalidate_below_breakout: boolean;
}

export interface MacroConfig {
  bull_flag: BullFlagConfig;
  hod_breakout: HodBreakoutConfig;
  enabled_hod_breakout: boolean;
  priority: string;
  max_active_bars: number;
}

export interface MicroRuleConfig {
  enabled: boolean;
  kind?: string;
  expected?: boolean;
  operator?: string;
  threshold?: number;
  reference?: string;
  tolerance?: number;
}

export interface MicroConfig {
  rules: Record<string, MicroRuleConfig>;
}

export interface PositionConfig {
  start_time: string;
  end_time: string;
  initial_equity: number;
  fixed_dollar_amount: number;
  stop_loss_offset: number;
  trail_step: number;
  trail_start_offset: number;
  force_flat_at_end: boolean;
  bar_interval_seconds: number;
}

export interface StrategyConfig {
  macro: MacroConfig;
  micro: MicroConfig;
  position: PositionConfig;
}

export interface ConfigSchema {
  macro: Record<string, unknown>;
  micro: Record<string, unknown>;
  position: Record<string, FieldMeta>;
}

export interface ConfigDefaultsResponse {
  values: StrategyConfig;
  field_schema: ConfigSchema;
}

export interface BacktestRunRequest {
  symbol: string;
  date: string;
  start?: string;
  end?: string;
  macro?: MacroConfig;
  micro?: MicroConfig;
  position?: PositionConfig;
}
