import { useEffect, useRef } from "react";
import {
  ColorType,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type CandlestickData,
  type HistogramData,
  type LineData,
  type SeriesMarker,
  type UTCTimestamp,
} from "lightweight-charts";
import type { ChartResponse } from "../api/types";

interface ChartViewProps {
  data: ChartResponse | null;
  focusTime?: number | null;
}

type ChartSeries = {
  candles: ISeriesApi<"Candlestick">;
  ema9: ISeriesApi<"Line">;
  vwap: ISeriesApi<"Line">;
  volume: ISeriesApi<"Histogram">;
  volMa: ISeriesApi<"Line">;
  macdHist: ISeriesApi<"Histogram">;
  macdLine: ISeriesApi<"Line">;
  macdSignal: ISeriesApi<"Line">;
};

const CHART_HEIGHT = 720;

export default function ChartView({ data, focusTime }: ChartViewProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ChartSeries | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#0d1117" },
        textColor: "#8b949e",
      },
      grid: {
        vertLines: { color: "#21262d" },
        horzLines: { color: "#21262d" },
      },
      width: containerRef.current.clientWidth,
      height: CHART_HEIGHT,
      timeScale: {
        timeVisible: true,
        secondsVisible: true,
        borderColor: "#30363d",
      },
      rightPriceScale: { borderColor: "#30363d" },
    });

    chart.priceScale("right").applyOptions({
      scaleMargins: { top: 0.05, bottom: 0.55 },
    });

    const candles = chart.addCandlestickSeries({
      upColor: "#26a69a",
      downColor: "#ef5350",
      borderVisible: false,
      wickUpColor: "#26a69a",
      wickDownColor: "#ef5350",
    });

    const ema9 = chart.addLineSeries({
      color: "#f0b429",
      lineWidth: 2,
      title: "EMA9",
      priceLineVisible: false,
      lastValueVisible: true,
    });

    const vwap = chart.addLineSeries({
      color: "#a371f7",
      lineWidth: 2,
      title: "VWAP",
      priceLineVisible: false,
      lastValueVisible: true,
    });

    const volume = chart.addHistogramSeries({
      priceScaleId: "volume",
      priceFormat: { type: "volume" },
      title: "Volume",
    });
    chart.priceScale("volume").applyOptions({
      scaleMargins: { top: 0.55, bottom: 0.28 },
    });

    const volMa = chart.addLineSeries({
      color: "#58a6ff",
      lineWidth: 1,
      priceScaleId: "volume",
      title: "Avg Vol",
      priceLineVisible: false,
      lastValueVisible: true,
    });

    const macdHist = chart.addHistogramSeries({
      priceScaleId: "macd",
      title: "MACD Hist",
    });
    chart.priceScale("macd").applyOptions({
      scaleMargins: { top: 0.76, bottom: 0.02 },
    });

    const macdLine = chart.addLineSeries({
      color: "#58a6ff",
      lineWidth: 1,
      priceScaleId: "macd",
      title: "MACD",
      priceLineVisible: false,
      lastValueVisible: true,
    });

    const macdSignal = chart.addLineSeries({
      color: "#f78166",
      lineWidth: 1,
      priceScaleId: "macd",
      title: "Signal",
      priceLineVisible: false,
      lastValueVisible: true,
    });

    chartRef.current = chart;
    seriesRef.current = { candles, ema9, vwap, volume, volMa, macdHist, macdLine, macdSignal };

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
    if (!series || !chart || !data) return;

    const candles: CandlestickData[] = data.bars.map((b) => ({
      time: b.time as UTCTimestamp,
      open: b.open,
      high: b.high,
      low: b.low,
      close: b.close,
    }));
    series.candles.setData(candles);

    const ema9Data: LineData[] = [];
    const vwapData: LineData[] = [];
    const volumeData: HistogramData[] = [];
    const volMaData: LineData[] = [];
    const macdHistData: HistogramData[] = [];
    const macdLineData: LineData[] = [];
    const macdSignalData: LineData[] = [];

    for (const b of data.bars) {
      const t = b.time as UTCTimestamp;
      if (b.ema_9 != null) ema9Data.push({ time: t, value: b.ema_9 });
      if (b.vwap != null) vwapData.push({ time: t, value: b.vwap });
      if (b.volume != null) {
        const up = b.close >= b.open;
        volumeData.push({
          time: t,
          value: b.volume,
          color: up ? "rgba(38,166,154,0.5)" : "rgba(239,83,80,0.5)",
        });
      }
      if (b.vol_ma != null) volMaData.push({ time: t, value: b.vol_ma });
      if (b.macd_hist != null) {
        macdHistData.push({
          time: t,
          value: b.macd_hist,
          color: b.macd_hist >= 0 ? "rgba(38,166,154,0.7)" : "rgba(239,83,80,0.7)",
        });
      }
      if (b.macd != null) macdLineData.push({ time: t, value: b.macd });
      if (b.macd_signal != null) macdSignalData.push({ time: t, value: b.macd_signal });
    }

    series.ema9.setData(ema9Data);
    series.vwap.setData(vwapData);
    series.volume.setData(volumeData);
    series.volMa.setData(volMaData);
    series.macdHist.setData(macdHistData);
    series.macdLine.setData(macdLineData);
    series.macdSignal.setData(macdSignalData);

    const markers: SeriesMarker<UTCTimestamp>[] = data.markers.map((m) => ({
      time: m.time as UTCTimestamp,
      position: m.position,
      color: m.color,
      shape: m.shape,
      text: m.text,
    }));
    series.candles.setMarkers(markers);
    chart.timeScale().fitContent();
  }, [data]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart || focusTime == null) return;
    chart.timeScale().scrollToPosition(-5, false);
    const from = (focusTime - 300) as UTCTimestamp;
    const to = (focusTime + 300) as UTCTimestamp;
    chart.timeScale().setVisibleRange({ from, to });
  }, [focusTime]);

  return (
    <div
      ref={containerRef}
      style={{
        width: "100%",
        minHeight: CHART_HEIGHT,
        borderRadius: 8,
        overflow: "hidden",
        border: "1px solid #30363d",
      }}
    />
  );
}
