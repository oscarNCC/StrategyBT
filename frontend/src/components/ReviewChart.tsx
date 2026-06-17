import { useEffect, useRef } from "react";
import {
  ColorType,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type CandlestickData,
  type SeriesMarker,
  type UTCTimestamp,
} from "lightweight-charts";
import type { BarPoint } from "../api/types";

interface ReviewChartProps {
  bars: BarPoint[];
  entryUnix: number;
  exitUnix: number;
  entryPrice: number;
  exitPrice: number;
  /** Seconds of padding around the [entry, exit] window to display. */
  padSeconds: number;
  title: string;
}

export default function ReviewChart({
  bars,
  entryUnix,
  exitUnix,
  entryPrice,
  exitPrice,
  padSeconds,
  title,
}: ReviewChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#0d1117" },
        textColor: "#8b949e",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: "#21262d" },
        horzLines: { color: "#21262d" },
      },
      width: containerRef.current.clientWidth,
      height: 360,
      timeScale: {
        timeVisible: true,
        secondsVisible: true,
        borderColor: "#30363d",
      },
      rightPriceScale: { borderColor: "#30363d" },
    });

    const candles = chart.addCandlestickSeries({
      upColor: "#26a69a",
      downColor: "#ef5350",
      borderVisible: false,
      wickUpColor: "#26a69a",
      wickDownColor: "#ef5350",
    });

    chartRef.current = chart;
    seriesRef.current = candles;

    const onResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener("resize", onResize);

    return () => {
      window.removeEventListener("resize", onResize);
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, []);

  useEffect(() => {
    const series = seriesRef.current;
    const chart = chartRef.current;
    if (!series || !chart) return;

    const from = entryUnix - padSeconds;
    const to = exitUnix + padSeconds;
    const visible: CandlestickData[] = bars
      .filter((b) => b.time >= from - padSeconds && b.time <= to + padSeconds)
      .map((b) => ({
        time: b.time as UTCTimestamp,
        open: b.open,
        high: b.high,
        low: b.low,
        close: b.close,
      }));

    series.setData(visible);

    const markers: SeriesMarker<UTCTimestamp>[] = [
      {
        time: entryUnix as UTCTimestamp,
        position: "belowBar",
        color: "#26a69a",
        shape: "arrowUp",
        text: `Buy @${entryPrice.toFixed(4)}`,
      },
      {
        time: exitUnix as UTCTimestamp,
        position: "aboveBar",
        color: "#f78166",
        shape: "arrowDown",
        text: `Sell @${exitPrice.toFixed(4)}`,
      },
    ];
    series.setMarkers(markers);

    try {
      chart.timeScale().setVisibleRange({
        from: from as UTCTimestamp,
        to: to as UTCTimestamp,
      });
    } catch {
      chart.timeScale().fitContent();
    }
  }, [bars, entryUnix, exitUnix, entryPrice, exitPrice, padSeconds]);

  return (
    <div>
      <h4 style={{ margin: "0 0 6px", fontSize: 13, fontWeight: 600, color: "#e6edf3" }}>
        {title}
      </h4>
      <div
        ref={containerRef}
        style={{
          width: "100%",
          height: 360,
          borderRadius: 8,
          overflow: "hidden",
          border: "1px solid #30363d",
        }}
      />
    </div>
  );
}
