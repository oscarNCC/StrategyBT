import type { CSSProperties } from "react";
import type { Level2Snapshot } from "../api/types";

interface Level2DepthProps {
  snapshot: Level2Snapshot | null;
  title?: string;
}

interface Row {
  price: number;
  size: number;
  total: number;
}

function cumulative(levels: [number, number][]): Row[] {
  let running = 0;
  return levels
    .map(([price, size]) => {
      running += size;
      return { price, size, total: running };
    });
}

export default function Level2Depth({ snapshot, title }: Level2DepthProps) {
  if (!snapshot) {
    return (
      <div style={emptyStyle}>
        <p style={{ color: "#8b949e", fontSize: 13 }}>
          {title ? `${title}: ` : ""}No Level 2 snapshot available.
        </p>
      </div>
    );
  }

  const bids = cumulative(snapshot.bids);
  const asks = cumulative([...snapshot.asks].reverse()).reverse();
  const maxSize = Math.max(
    1,
    ...bids.map((b) => b.size),
    ...asks.map((a) => a.size)
  );
  const lastBidTotal = bids.length > 0 ? bids[bids.length - 1].total : 0;
  const firstAskTotal = asks.length > 0 ? asks[0].total : 0;
  const maxTotal = Math.max(1, lastBidTotal, firstAskTotal);

  return (
    <div style={containerStyle}>
      {title && <h4 style={titleStyle}>{title}</h4>}
      <div style={gridStyle}>
        <DepthColumn
          rows={asks}
          side="ask"
          maxSize={maxSize}
          maxTotal={maxTotal}
        />
        <DepthColumn
          rows={bids}
          side="bid"
          maxSize={maxSize}
          maxTotal={maxTotal}
        />
      </div>
    </div>
  );
}

interface DepthColumnProps {
  rows: Row[];
  side: "bid" | "ask";
  maxSize: number;
  maxTotal: number;
}

function DepthColumn({ rows, side, maxSize, maxTotal }: DepthColumnProps) {
  const color = side === "bid" ? "rgba(38,166,154,0.45)" : "rgba(239,83,80,0.45)";
  const textColor = side === "bid" ? "#3fb950" : "#f85149";
  const label = side === "bid" ? "BID" : "ASK";

  return (
    <div style={{ flex: 1, minWidth: 0 }}>
      <div style={{ ...headerStyle, color: textColor }}>{label}</div>
      {rows.length === 0 && (
        <p style={{ color: "#8b949e", fontSize: 12, padding: "6px 8px" }}>empty</p>
      )}
      {rows.map((r, i) => {
        const widthPct = Math.max(2, (r.size / maxSize) * 100);
        const totalPct = Math.min(100, (r.total / maxTotal) * 100);
        return (
          <div key={`${side}-${i}`} style={rowStyle}>
            <div
              style={{
                position: "absolute",
                top: 0,
                bottom: 0,
                [side === "bid" ? "left" : "right"]: 0,
                width: `${widthPct}%`,
                background: color,
              }}
            />
            <div style={{ ...cellStyle, position: "relative", zIndex: 1, fontWeight: 600 }}>
              {r.price.toFixed(4)}
            </div>
            <div style={{ ...cellStyle, position: "relative", zIndex: 1 }}>{r.size}</div>
            <div style={{ ...cellStyle, position: "relative", zIndex: 1, color: "#8b949e" }}>
              {totalPct.toFixed(0)}%
            </div>
          </div>
        );
      })}
    </div>
  );
}

const containerStyle: CSSProperties = {
  border: "1px solid #30363d",
  borderRadius: 8,
  background: "#0d1117",
  padding: 12,
};

const emptyStyle: CSSProperties = {
  border: "1px dashed #30363d",
  borderRadius: 8,
  padding: 24,
  textAlign: "center",
};

const titleStyle: CSSProperties = {
  margin: "0 0 8px",
  fontSize: 13,
  fontWeight: 600,
  color: "#e6edf3",
};

const gridStyle: CSSProperties = {
  display: "flex",
  gap: 8,
};

const headerStyle: CSSProperties = {
  display: "grid",
  gridTemplateColumns: "1fr 1fr 1fr",
  fontSize: 11,
  fontWeight: 600,
  padding: "4px 8px",
  borderBottom: "1px solid #21262d",
};

const rowStyle: CSSProperties = {
  position: "relative",
  display: "grid",
  gridTemplateColumns: "1fr 1fr 1fr",
  fontSize: 12,
  fontFamily: "monospace",
  borderBottom: "1px solid rgba(33,38,45,0.5)",
};

const cellStyle: CSSProperties = {
  padding: "4px 8px",
};
