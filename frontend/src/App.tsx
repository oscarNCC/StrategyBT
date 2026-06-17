import { useCallback, useEffect, useState } from "react";
import {
  fetchChart,
  fetchConfigDefaults,
  fetchRecords,
  fetchReview,
  fetchSymbols,
  fetchTradeFiles,
  runBacktest,
} from "./api/client";
import type {
  ChartResponse,
  ConfigSchema,
  RecordInfo,
  ReviewSnapshot,
  StrategyConfig,
} from "./api/types";
import BacktestPanel from "./components/BacktestPanel";
import ChartView from "./components/ChartView";
import ReviewPage from "./components/ReviewPage";
import StrategyConfigPanel from "./components/StrategyConfigPanel";
import TradesTable from "./components/TradesTable";

type Mode = "backtest" | "review";

export default function App() {
  const [mode, setMode] = useState<Mode>("backtest");

  // Backtest state
  const [symbol, setSymbol] = useState("BNAI");
  const [date, setDate] = useState("2026-02-05");
  const [start, setStart] = useState("06:00");
  const [end, setEnd] = useState("10:00");
  const [recordId, setRecordId] = useState("");
  const [records, setRecords] = useState<RecordInfo[]>([]);
  const [chart, setChart] = useState<ChartResponse | null>(null);
  const [stats, setStats] = useState<string | null>(null);
  const [focusTime, setFocusTime] = useState<number | null>(null);
  const [selectedTrade, setSelectedTrade] = useState<number | null>(null);
  const [strategyConfig, setStrategyConfig] = useState<StrategyConfig | null>(null);
  const [configSchema, setConfigSchema] = useState<ConfigSchema | null>(null);

  // Review state
  const [reviewSymbol, setReviewSymbol] = useState("RGTZ");
  const [tradeFile, setTradeFile] = useState("");
  const [tradeFiles, setTradeFiles] = useState<string[]>([]);
  const [review, setReview] = useState<ReviewSnapshot | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refreshRecords = useCallback(async () => {
    try {
      setRecords(await fetchRecords());
    } catch {
      /* API may be offline */
    }
  }, []);

  useEffect(() => {
    if (mode === "backtest") {
      refreshRecords();
      fetchSymbols().catch(() => {});
      fetchConfigDefaults()
        .then((res) => {
          setStrategyConfig(res.values);
          setConfigSchema(res.field_schema);
        })
        .catch(() => {});
    } else {
      fetchTradeFiles()
        .then((files) => {
          setTradeFiles(files);
          if (!tradeFile && files.length > 0) setTradeFile(files[0]);
        })
        .catch(() => {});
    }
  }, [mode, refreshRecords, symbol, tradeFile]);

  const handleRun = async () => {
    setLoading(true);
    setError(null);
    setStats(null);
    try {
      const result = await runBacktest({
        symbol,
        date,
        start,
        end,
        macro: strategyConfig?.macro,
        micro: strategyConfig?.micro,
        position: strategyConfig?.position,
      });
      setChart(result.chart);
      setRecordId(result.record_id);
      setStats(
        `Ticks: ${result.ticks_processed} | Entries: ${result.entry_signals} | ` +
          `Trades: ${result.trades.length} | Equity: $${result.final_equity.toFixed(2)}`
      );
      await refreshRecords();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  const handleLoadChart = async () => {
    setLoading(true);
    setError(null);
    setStats(null);
    try {
      const data = await fetchChart({
        symbol,
        date,
        record_id: recordId || undefined,
        start,
        end,
      });
      setChart(data);
      setStats(
        `Bars: ${data.bars.length} | Trades: ${data.trades.length}` +
          (data.record_id ? ` | Record: ${data.record_id}` : "")
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  const handleLoadReview = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchReview({
        symbol: reviewSymbol,
        trade_file: tradeFile,
        start,
        end,
      });
      setReview(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 1280, margin: "0 auto", padding: "0 20px 32px" }}>
      <header style={{ padding: "20px 0 8px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <h1 style={{ margin: 0, fontSize: 22, fontWeight: 600 }}>StrategyBT</h1>
          <div style={{ display: "flex", gap: 4 }}>
            <button
              style={mode === "backtest" ? tabActive : tabIdle}
              onClick={() => setMode("backtest")}
            >
              Backtest
            </button>
            <button
              style={mode === "review" ? tabActive : tabIdle}
              onClick={() => setMode("review")}
            >
              Trade Review
            </button>
          </div>
        </div>
        <p style={{ margin: "6px 0 0", color: "#8b949e", fontSize: 14 }}>
          {mode === "backtest"
            ? "TradingView Lightweight Charts · Bull-Flag / Micro backtest"
            : "Broker TradeHistory 复盘 · 10s/1min 图 + Level 2 深度"}
        </p>
      </header>

      {error && (
        <div
          style={{
            padding: 12,
            marginBottom: 12,
            borderRadius: 6,
            background: "rgba(248,81,73,0.15)",
            color: "#f85149",
            fontSize: 14,
          }}
        >
          {error}
        </div>
      )}

      {mode === "backtest" && (
        <>
          <BacktestPanel
            symbol={symbol}
            date={date}
            start={start}
            end={end}
            recordId={recordId}
            records={records}
            loading={loading}
            onSymbolChange={setSymbol}
            onDateChange={setDate}
            onStartChange={setStart}
            onEndChange={setEnd}
            onRecordChange={setRecordId}
            onRun={handleRun}
            onLoadChart={handleLoadChart}
          />

          {strategyConfig && configSchema && (
            <StrategyConfigPanel
              config={strategyConfig}
              schema={configSchema}
              onChange={setStrategyConfig}
            />
          )}

          {stats && (
            <p style={{ color: "#8b949e", fontSize: 13, margin: "0 0 12px" }}>{stats}</p>
          )}

          <ChartView data={chart} focusTime={focusTime} />

          <section style={{ marginTop: 24 }}>
            <h2 style={{ fontSize: 16, marginBottom: 12 }}>Trades</h2>
            <TradesTable
              trades={chart?.trades ?? []}
              selectedIndex={selectedTrade}
              onSelect={(i, t) => {
                setSelectedTrade(i);
                setFocusTime(t);
              }}
            />
          </section>
        </>
      )}

      {mode === "review" && (
        <>
          <ReviewControls
            symbol={reviewSymbol}
            tradeFile={tradeFile}
            tradeFiles={tradeFiles}
            start={start}
            end={end}
            loading={loading}
            onSymbolChange={setReviewSymbol}
            onTradeFileChange={setTradeFile}
            onStartChange={setStart}
            onEndChange={setEnd}
            onLoad={handleLoadReview}
          />

          {review && <ReviewPage data={review} />}
        </>
      )}
    </div>
  );
}

interface ReviewControlsProps {
  symbol: string;
  tradeFile: string;
  tradeFiles: string[];
  start: string;
  end: string;
  loading: boolean;
  onSymbolChange: (v: string) => void;
  onTradeFileChange: (v: string) => void;
  onStartChange: (v: string) => void;
  onEndChange: (v: string) => void;
  onLoad: () => void;
}

function ReviewControls({
  symbol,
  tradeFile,
  tradeFiles,
  start,
  end,
  loading,
  onSymbolChange,
  onTradeFileChange,
  onStartChange,
  onEndChange,
  onLoad,
}: ReviewControlsProps) {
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
          placeholder="RGTZ"
        />
      </label>
      <label style={labelStyle}>
        TradeHistory File
        <select
          style={inputStyle}
          value={tradeFile}
          onChange={(e) => onTradeFileChange(e.target.value)}
        >
          {tradeFiles.length === 0 && <option value="">— no files —</option>}
          {tradeFiles.map((f) => (
            <option key={f} value={f}>
              {f}
            </option>
          ))}
        </select>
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
      <button style={btnPrimary} onClick={onLoad} disabled={loading || !tradeFile}>
        {loading ? "Loading…" : "Load Review"}
      </button>
    </div>
  );
}

const tabActive: React.CSSProperties = {
  padding: "6px 14px",
  borderRadius: 6,
  border: "1px solid #388bfd",
  background: "rgba(56,139,253,0.2)",
  color: "#58a6ff",
  cursor: "pointer",
  fontWeight: 600,
  fontSize: 13,
};

const tabIdle: React.CSSProperties = {
  padding: "6px 14px",
  borderRadius: 6,
  border: "1px solid #30363d",
  background: "#21262d",
  color: "#8b949e",
  cursor: "pointer",
  fontSize: 13,
};

const labelStyle: React.CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: 4,
  fontSize: 12,
  color: "#8b949e",
};

const inputStyle: React.CSSProperties = {
  padding: "8px 10px",
  borderRadius: 6,
  border: "1px solid #30363d",
  background: "#161b22",
  color: "#e6edf3",
  minWidth: 120,
};

const btnPrimary: React.CSSProperties = {
  padding: "8px 16px",
  borderRadius: 6,
  border: "none",
  background: "#238636",
  color: "#fff",
  cursor: "pointer",
  fontWeight: 600,
};
