import type {
  BacktestRunRequest,
  BacktestRunResponse,
  ChartResponse,
  ConfigDefaultsResponse,
  RecordInfo,
  ReviewSnapshot,
  SymbolDateItem,
} from "./types";

const BASE = "/api";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export function fetchSymbols(): Promise<SymbolDateItem[]> {
  return request(`${BASE}/symbols`);
}

export function fetchRecords(): Promise<RecordInfo[]> {
  return request(`${BASE}/records`);
}

export function fetchConfigDefaults(): Promise<ConfigDefaultsResponse> {
  return request(`${BASE}/config/defaults`);
}

export function runBacktest(body: BacktestRunRequest): Promise<BacktestRunResponse> {
  return request(`${BASE}/backtest/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export function fetchChart(params: {
  symbol: string;
  date: string;
  record_id?: string;
  start?: string;
  end?: string;
}): Promise<ChartResponse> {
  const q = new URLSearchParams({
    symbol: params.symbol,
    date: params.date,
  });
  if (params.record_id) q.set("record_id", params.record_id);
  if (params.start) q.set("start", params.start);
  if (params.end) q.set("end", params.end);
  return request(`${BASE}/chart?${q.toString()}`);
}

export function fetchTradeFiles(): Promise<string[]> {
  return request(`${BASE}/review/files`);
}

export function fetchReview(params: {
  symbol: string;
  trade_file: string;
  date?: string;
  start?: string;
  end?: string;
}): Promise<ReviewSnapshot> {
  const q = new URLSearchParams({
    symbol: params.symbol,
    trade_file: params.trade_file,
  });
  if (params.date) q.set("date", params.date);
  if (params.start) q.set("start", params.start);
  if (params.end) q.set("end", params.end);
  return request(`${BASE}/review?${q.toString()}`);
}
