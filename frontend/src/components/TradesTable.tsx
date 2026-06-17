import type { CSSProperties } from "react";
import type { TradeRecord } from "../api/types";

interface TradesTableProps {
  trades: TradeRecord[];
  selectedIndex: number | null;
  onSelect: (index: number, entryUnix: number) => void;
}

function toUnix(iso: string): number {
  return Math.floor(new Date(iso).getTime() / 1000);
}

export default function TradesTable({
  trades,
  selectedIndex,
  onSelect,
}: TradesTableProps) {
  if (trades.length === 0) {
    return (
      <p style={{ color: "#8b949e", fontSize: 14 }}>No trades for this run.</p>
    );
  }

  return (
    <div style={{ overflowX: "auto" }}>
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
        <thead>
          <tr style={{ borderBottom: "1px solid #30363d", color: "#8b949e" }}>
            <th style={th}>Entry</th>
            <th style={th}>Exit</th>
            <th style={th}>Entry $</th>
            <th style={th}>Exit $</th>
            <th style={th}>Shares</th>
            <th style={th}>Net PnL</th>
            <th style={th}>Macro</th>
            <th style={th}>Exit</th>
          </tr>
        </thead>
        <tbody>
          {trades.map((t, i) => (
            <tr
              key={`${t.entry_time}-${i}`}
              onClick={() => onSelect(i, toUnix(t.entry_time))}
              style={{
                borderBottom: "1px solid #21262d",
                cursor: "pointer",
                background:
                  selectedIndex === i ? "rgba(56,139,253,0.15)" : "transparent",
              }}
            >
              <td style={td}>{formatTime(t.entry_time)}</td>
              <td style={td}>{formatTime(t.exit_time)}</td>
              <td style={td}>{t.entry_price.toFixed(4)}</td>
              <td style={td}>{t.exit_price.toFixed(4)}</td>
              <td style={td}>{t.shares}</td>
              <td
                style={{
                  ...td,
                  color: t.net_pnl >= 0 ? "#3fb950" : "#f85149",
                }}
              >
                {t.net_pnl.toFixed(2)}
              </td>
              <td style={td}>{t.macro_state}</td>
              <td style={td}>{t.exit_reason}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString();
  } catch {
    return iso;
  }
}

const th: CSSProperties = {
  textAlign: "left",
  padding: "8px 10px",
  fontWeight: 500,
};

const td: CSSProperties = {
  padding: "8px 10px",
};
