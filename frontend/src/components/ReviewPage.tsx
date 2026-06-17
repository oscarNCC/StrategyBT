import { useMemo, useState } from "react";
import type { CSSProperties } from "react";
import type { RealTrade, ReviewSnapshot } from "../api/types";
import ReviewChart from "./ReviewChart";
import Level2Depth from "./Level2Depth";

interface ReviewPageProps {
  data: ReviewSnapshot;
}

function toUnix(iso: string): number {
  return Math.floor(new Date(iso).getTime() / 1000);
}

function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString();
  } catch {
    return iso;
  }
}

export default function ReviewPage({ data }: ReviewPageProps) {
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [l2Focus, setL2Focus] = useState<"entry" | "exit">("entry");

  const trade: RealTrade | null = data.trades[selectedIdx] ?? data.trades[0] ?? null;

  const entryL2 = useMemo(() => {
    if (!trade) return null;
    return data.level2[`entry:${trade.entry_time}`] ?? null;
  }, [data.level2, trade]);

  const exitL2 = useMemo(() => {
    if (!trade) return null;
    return data.level2[`exit:${trade.exit_time}`] ?? null;
  }, [data.level2, trade]);

  if (data.trades.length === 0) {
    return (
      <p style={{ color: "#8b949e", fontSize: 14, padding: 16 }}>
        No paired trades in {data.trade_file ?? "this file"}.
      </p>
    );
  }

  if (!trade) return null;

  const entryUnix = toUnix(trade.entry_time);
  const exitUnix = toUnix(trade.exit_time);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {data.missing_tick_file && (
        <div style={warnStyle}>
          Tick file missing for {data.symbol} {data.trade_date}. Run the
          downloader to populate 10s / 1m charts:
          <code style={codeStyle}>
            python StrategyBT/run_download.py --symbol {data.symbol} --date{" "}
            {data.trade_date}
          </code>
        </div>
      )}

      <section>
        <h3 style={sectionTitle}>Trades ({data.trades.length})</h3>
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ borderBottom: "1px solid #30363d", color: "#8b949e" }}>
                <th style={th}>#</th>
                <th style={th}>Entry</th>
                <th style={th}>Exit</th>
                <th style={th}>Entry $</th>
                <th style={th}>Exit $</th>
                <th style={th}>Shares</th>
                <th style={th}>Gross</th>
                <th style={th}>Net</th>
              </tr>
            </thead>
            <tbody>
              {data.trades.map((t, i) => (
                <tr
                  key={`${t.entry_time}-${i}`}
                  onClick={() => {
                    setSelectedIdx(i);
                  }}
                  style={{
                    borderBottom: "1px solid #21262d",
                    cursor: "pointer",
                    background:
                      selectedIdx === i ? "rgba(56,139,253,0.15)" : "transparent",
                  }}
                >
                  <td style={td}>{i + 1}</td>
                  <td style={td}>{formatTime(t.entry_time)}</td>
                  <td style={td}>{formatTime(t.exit_time)}</td>
                  <td style={td}>{t.entry_price.toFixed(4)}</td>
                  <td style={td}>{t.exit_price.toFixed(4)}</td>
                  <td style={td}>{t.shares}</td>
                  <td style={{ ...td, color: t.gross_pnl >= 0 ? "#3fb950" : "#f85149" }}>
                    {t.gross_pnl.toFixed(2)}
                  </td>
                  <td style={{ ...td, color: t.net_pnl >= 0 ? "#3fb950" : "#f85149" }}>
                    {t.net_pnl.toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section
        style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}
      >
        <ReviewChart
          bars={data.bars_10s}
          entryUnix={entryUnix}
          exitUnix={exitUnix}
          entryPrice={trade.entry_price}
          exitPrice={trade.exit_price}
          padSeconds={5}
          title={`10s Chart — ${data.symbol} (entry-5s → exit+5s)`}
        />
        <ReviewChart
          bars={data.bars_1m}
          entryUnix={entryUnix}
          exitUnix={exitUnix}
          entryPrice={trade.entry_price}
          exitPrice={trade.exit_price}
          padSeconds={60}
          title={`1min Chart — ${data.symbol} (context ±60s)`}
        />
      </section>

      <section>
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
          <h3 style={{ ...sectionTitle, margin: 0 }}>Level 2 Depth</h3>
          <div style={{ display: "flex", gap: 4 }}>
            <button
              style={l2Focus === "entry" ? toggleActive : toggleIdle}
              onClick={() => setL2Focus("entry")}
            >
              Entry {formatTime(trade.entry_time)}
            </button>
            <button
              style={l2Focus === "exit" ? toggleActive : toggleIdle}
              onClick={() => setL2Focus("exit")}
            >
              Exit {formatTime(trade.exit_time)}
            </button>
          </div>
          {!data.has_level2 && (
            <span style={{ color: "#8b949e", fontSize: 12 }}>
              (no L2 data — download with{" "}
              <code>--schema mbp-10</code>)
            </span>
          )}
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
          <Level2Depth
            snapshot={l2Focus === "entry" ? entryL2 : null}
            title="Entry Snapshot"
          />
          <Level2Depth
            snapshot={l2Focus === "exit" ? exitL2 : null}
            title="Exit Snapshot"
          />
        </div>
      </section>
    </div>
  );
}

const sectionTitle: CSSProperties = {
  fontSize: 15,
  fontWeight: 600,
  margin: "0 0 8px",
  color: "#e6edf3",
};

const th: CSSProperties = {
  textAlign: "left",
  padding: "8px 10px",
  fontWeight: 500,
};

const td: CSSProperties = {
  padding: "8px 10px",
};

const warnStyle: CSSProperties = {
  padding: 12,
  borderRadius: 6,
  background: "rgba(187,128,9,0.15)",
  color: "#d29922",
  fontSize: 13,
  display: "flex",
  flexDirection: "column",
  gap: 6,
};

const codeStyle: CSSProperties = {
  background: "rgba(0,0,0,0.3)",
  padding: "2px 6px",
  borderRadius: 4,
  fontFamily: "monospace",
  fontSize: 12,
};

const toggleActive: CSSProperties = {
  padding: "4px 10px",
  borderRadius: 6,
  border: "1px solid #388bfd",
  background: "rgba(56,139,253,0.2)",
  color: "#58a6ff",
  cursor: "pointer",
  fontSize: 12,
  fontWeight: 600,
};

const toggleIdle: CSSProperties = {
  padding: "4px 10px",
  borderRadius: 6,
  border: "1px solid #30363d",
  background: "#21262d",
  color: "#8b949e",
  cursor: "pointer",
  fontSize: 12,
};
