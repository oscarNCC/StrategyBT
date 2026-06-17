import type { CSSProperties } from "react";
import type { RecordInfo } from "../api/types";

interface BacktestPanelProps {
  symbol: string;
  date: string;
  start: string;
  end: string;
  recordId: string;
  records: RecordInfo[];
  loading: boolean;
  onSymbolChange: (v: string) => void;
  onDateChange: (v: string) => void;
  onStartChange: (v: string) => void;
  onEndChange: (v: string) => void;
  onRecordChange: (v: string) => void;
  onRun: () => void;
  onLoadChart: () => void;
}

export default function BacktestPanel({
  symbol,
  date,
  start,
  end,
  recordId,
  records,
  loading,
  onSymbolChange,
  onDateChange,
  onStartChange,
  onEndChange,
  onRecordChange,
  onRun,
  onLoadChart,
}: BacktestPanelProps) {
  return (
    <div
      style={{
        display: "flex",
        flexWrap: "wrap",
        gap: 12,
        alignItems: "flex-end",
        padding: "16px 0",
      }}
    >
      <label style={labelStyle}>
        Symbol
        <input
          style={inputStyle}
          value={symbol}
          onChange={(e) => onSymbolChange(e.target.value.toUpperCase())}
          placeholder="BCDA"
        />
      </label>
      <label style={labelStyle}>
        Date
        <input
          style={inputStyle}
          type="date"
          value={date}
          onChange={(e) => onDateChange(e.target.value)}
        />
      </label>
      <label style={labelStyle}>
        Start (ET)
        <input
          style={inputStyle}
          value={start}
          onChange={(e) => onStartChange(e.target.value)}
          placeholder="06:00"
        />
      </label>
      <label style={labelStyle}>
        End (ET)
        <input
          style={inputStyle}
          value={end}
          onChange={(e) => onEndChange(e.target.value)}
          placeholder="10:00"
        />
      </label>
      <label style={labelStyle}>
        History Record
        <select
          style={inputStyle}
          value={recordId}
          onChange={(e) => onRecordChange(e.target.value)}
        >
          <option value="">— latest / none —</option>
          {records.map((r) => (
            <option key={r.record_id} value={r.record_id}>
              {r.filename} ({r.trade_count} trades)
            </option>
          ))}
        </select>
      </label>
      <button style={btnPrimary} onClick={onRun} disabled={loading}>
        {loading ? "Running…" : "Run Backtest"}
      </button>
      <button style={btnSecondary} onClick={onLoadChart} disabled={loading}>
        Load Chart
      </button>
    </div>
  );
}

const labelStyle: CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: 4,
  fontSize: 12,
  color: "#8b949e",
};

const inputStyle: CSSProperties = {
  padding: "8px 10px",
  borderRadius: 6,
  border: "1px solid #30363d",
  background: "#161b22",
  color: "#e6edf3",
  minWidth: 120,
};

const btnPrimary: CSSProperties = {
  padding: "8px 16px",
  borderRadius: 6,
  border: "none",
  background: "#238636",
  color: "#fff",
  cursor: "pointer",
  fontWeight: 600,
};

const btnSecondary: CSSProperties = {
  padding: "8px 16px",
  borderRadius: 6,
  border: "1px solid #30363d",
  background: "#21262d",
  color: "#e6edf3",
  cursor: "pointer",
};
