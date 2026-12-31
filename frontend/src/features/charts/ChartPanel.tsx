/** Chart panel — renders statistical charts from analysis results. */

import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ChartSpec } from "../../api/client";

const COLORS = ["#1a73e8", "#34a853", "#ea4335", "#fbbc04", "#9c27b0", "#00bcd4"];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function recordData(spec: ChartSpec): Record<string, unknown>[] {
  const rows: Record<string, unknown>[] = [];
  if (Array.isArray(spec.data)) {
    for (const item of spec.data) {
      if (isRecord(item)) rows.push(item);
    }
  }
  return rows;
}

function stringList(value: unknown): string[] {
  const items: string[] = [];
  if (Array.isArray(value)) {
    for (const item of value) {
      if (typeof item === "string") items.push(item);
    }
  }
  return items;
}

function outliersOf(row: Record<string, unknown>): number[] {
  const result: number[] = [];
  if (!Array.isArray(row.outliers)) return result;
  for (const item of row.outliers) {
    const value = Number(item);
    if (Number.isFinite(value)) result.push(value);
  }
  return result;
}

function HistogramChart({ spec }: { spec: ChartSpec }) {
  const data = recordData(spec);
  const density = spec.density ?? [];
  return (
    <>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={data} margin={{ top: 8, right: 16, bottom: 32, left: 40 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis dataKey="x" tick={{ fontSize: 11 }} angle={-25} textAnchor="end" height={60} />
          <YAxis tick={{ fontSize: 11 }} />
          <Tooltip />
          <Bar dataKey="count" fill={COLORS[0]} radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
      {density.length > 0 && (
        <div style={{ marginTop: 4 }}>
          <div style={{ fontSize: 11, color: "#888", marginBottom: 4 }}>Density (KDE)</div>
          <ResponsiveContainer width="100%" height={120}>
            <LineChart data={density} margin={{ top: 4, right: 16, bottom: 16, left: 40 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="x" type="number" domain={["auto", "auto"]} tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line type="monotone" dataKey="density" dot={false} stroke={COLORS[0]} strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </>
  );
}

function SimpleBarChart({ spec }: { spec: ChartSpec }) {
  const data = recordData(spec);
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data} margin={{ top: 8, right: 16, bottom: 32, left: 40 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis dataKey="name" tick={{ fontSize: 11 }} angle={-25} textAnchor="end" height={60} />
        <YAxis tick={{ fontSize: 11 }} />
        <Tooltip />
        <Bar dataKey="value" fill={COLORS[1]} radius={[3, 3, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

function GroupedBarChart({ spec }: { spec: ChartSpec }) {
  const series = spec.series ?? [];
  const categories = spec.categories ?? stringList(spec.data);
  const rows = categories.map((cat, i) => {
    const row: Record<string, unknown> = { name: cat };
    series.forEach((s) => { row[s.name] = s.data[i] ?? 0; });
    return row;
  });

  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={rows} margin={{ top: 8, right: 16, bottom: 32, left: 40 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis dataKey="name" tick={{ fontSize: 11 }} />
        <YAxis tick={{ fontSize: 11 }} />
        <Tooltip />
        <Legend wrapperStyle={{ fontSize: 11 }} />
        {series.map((s, i) => (
          <Bar key={s.name} dataKey={s.name} fill={COLORS[i % COLORS.length]} radius={[3, 3, 0, 0]} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

function ScatterPlot({ spec }: { spec: ChartSpec }) {
  const points = recordData(spec);
  const line = spec.line ?? [];
  const ciUpper = spec.ci_upper ?? [];
  const ciLower = spec.ci_lower ?? [];
  const xLabel = spec.x_label;
  const yLabel = spec.y_label ?? "";

  if (line.length > 0) {
    const scatterData = points.map((p) => ({ x: Number(p.x), y: Number(p.y) }));
    const lineData = line.map((p, i) => ({
      x: Number(p.x),
      y: Number(p.y),
      ci_upper: ciUpper[i],
      ci_lower: ciLower[i],
    }));
    const hasCi = ciUpper.length === lineData.length && ciLower.length === lineData.length;
    return (
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart margin={{ top: 8, right: 16, bottom: 32, left: 48 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis
            dataKey="x"
            type="number"
            domain={["auto", "auto"]}
            tick={{ fontSize: 11 }}
            label={{ value: xLabel, position: "bottom", fontSize: 12 }}
          />
          <YAxis
            type="number"
            tick={{ fontSize: 11 }}
            label={{ value: yLabel, angle: -90, position: "left", fontSize: 12 }}
          />
          <Tooltip />
          <Scatter name="observed" data={scatterData} fill={COLORS[0]} opacity={0.5} />
          {hasCi && (
            <Line
              name="95% CI lower"
              data={lineData}
              dataKey="ci_lower"
              stroke={COLORS[3]}
              strokeDasharray="4 4"
              dot={false}
              strokeWidth={1}
            />
          )}
          {hasCi && (
            <Line
              name="95% CI upper"
              data={lineData}
              dataKey="ci_upper"
              stroke={COLORS[3]}
              strokeDasharray="4 4"
              dot={false}
              strokeWidth={1}
            />
          )}
          <Line name="fitted" data={lineData} dataKey="y" stroke={COLORS[2]} dot={false} strokeWidth={2} />
        </ComposedChart>
      </ResponsiveContainer>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <ScatterChart margin={{ top: 8, right: 16, bottom: 32, left: 48 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis
          dataKey="x"
          type="number"
          domain={["auto", "auto"]}
          tick={{ fontSize: 11 }}
          label={{ value: xLabel, position: "bottom", fontSize: 12 }}
        />
        <YAxis
          dataKey="y"
          type="number"
          tick={{ fontSize: 11 }}
          label={{ value: yLabel, angle: -90, position: "left", fontSize: 12 }}
        />
        <Tooltip cursor={{ strokeDasharray: "3 3" }} />
        <Scatter
          data={points.map((p) => ({ x: Number(p.x), y: Number(p.y) }))}
          fill={COLORS[0]}
          opacity={0.6}
        />
      </ScatterChart>
    </ResponsiveContainer>
  );
}

function BoxPlot({ spec }: { spec: ChartSpec }) {
  const data = recordData(spec);
  if (!data.length) return null;
  const chartH = 260;
  const margin = { top: 20, right: 30, bottom: 50, left: 60 };
  const plotW = 600;
  const plotH = chartH - margin.top - margin.bottom;
  const n = data.length;
  const barW = Math.min(60, (plotW - 60) / n * 0.6);
  const allVals = data.flatMap((d) => [
    Number(d.min), Number(d.max), Number(d.whisker_low), Number(d.whisker_high),
    ...outliersOf(d),
  ]);
  const vMin = Math.min(...allVals);
  const vMax = Math.max(...allVals);
  const range = vMax - vMin || 1;
  const scaleY = (v: number) => margin.top + plotH - ((v - vMin) / range) * plotH;
  const xCenter = (i: number) => margin.left + (plotW / n) * (i + 0.5);

  return (
    <div style={{ width: "100%", maxWidth: 700, margin: "0 auto" }}>
      <svg viewBox={`0 0 ${plotW + margin.left + margin.right} ${chartH}`} style={{ width: "100%", height: chartH }}>
        {/* Y grid */}
        {[0, 0.25, 0.5, 0.75, 1].map((frac) => {
          const y = scaleY(vMin + range * frac);
          return (
            <g key={frac}>
              <line x1={margin.left} y1={y} x2={margin.left + plotW} y2={y} stroke="#f0f0f0" strokeDasharray="3 3" />
              <text x={margin.left - 6} y={y + 4} textAnchor="end" fontSize={11} fill="#888">
                {(vMin + range * frac).toFixed(2)}
              </text>
            </g>
          );
        })}
        {/* Boxes */}
        {data.map((d, i) => {
          const cx = xCenter(i);
          const q1y = scaleY(Number(d.q1));
          const medY = scaleY(Number(d.median));
          const q3y = scaleY(Number(d.q3));
          const wLow = scaleY(Number(d.whisker_low));
          const wHigh = scaleY(Number(d.whisker_high));
          const color = COLORS[i % COLORS.length];
          return (
            <g key={i}>
              <line x1={cx - barW / 2} y1={wLow} x2={cx + barW / 2} y2={wLow} stroke={color} strokeWidth={1} />
              <line x1={cx} y1={wLow} x2={cx} y2={q1y} stroke={color} strokeWidth={1.5} />
              <rect x={cx - barW / 2} y={q3y} width={barW} height={q1y - q3y} fill={color} opacity={0.3} stroke={color} />
              <line x1={cx - barW / 2} y1={medY} x2={cx + barW / 2} y2={medY} stroke={color} strokeWidth={2} />
              <line x1={cx} y1={q3y} x2={cx} y2={wHigh} stroke={color} strokeWidth={1.5} />
              <line x1={cx - barW / 2} y1={wHigh} x2={cx + barW / 2} y2={wHigh} stroke={color} strokeWidth={1} />
              {outliersOf(d).map((o, j) => (
                <circle key={j} cx={cx} cy={scaleY(o)} r={3} fill={color} opacity={0.5} />
              ))}
              <text x={cx} y={margin.top + plotH + 16} textAnchor="middle" fontSize={11} fill="#555">
                {String(d.name)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function ChartPanel({ charts }: { charts: ChartSpec[] }) {
  if (!charts || charts.length === 0) return null;

  return (
    <div style={{ marginTop: 16 }}>
      {charts.map((spec, i) => (
        <div key={i} style={{ marginBottom: 20, border: "1px solid #e0e0e0", borderRadius: 8, padding: 12, background: "#fff" }}>
          <div style={{ fontSize: 13, fontWeight: 600, color: "#444", marginBottom: 8 }}>{spec.title}</div>
          {spec.chart_type === "histogram" && <HistogramChart spec={spec} />}
          {spec.chart_type === "bar" && <SimpleBarChart spec={spec} />}
          {spec.chart_type === "grouped_bar" && <GroupedBarChart spec={spec} />}
          {(spec.chart_type === "scatter" || spec.chart_type === "scatter_with_line") && <ScatterPlot spec={spec} />}
          {spec.chart_type === "box" && <BoxPlot spec={spec} />}
        </div>
      ))}
    </div>
  );
}
