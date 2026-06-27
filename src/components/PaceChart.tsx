"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatDate, formatPace, paceSecondsPerKm, type RunDTO } from "@/lib/format";

export default function PaceChart({ runs }: { runs: RunDTO[] }) {
  const data = runs.map((r) => ({
    date: formatDate(r.date),
    pace: paceSecondsPerKm(r.distance, r.duration) ?? 0,
    distanceKm: Number((r.distance / 1000).toFixed(2)),
  }));

  if (data.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-2xl border border-dashed border-slate-800 text-slate-500">
        Add a run to see your pace trend.
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
      <h3 className="mb-4 text-sm font-semibold text-slate-300">Pace trend (lower is faster)</h3>
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey="date" stroke="#64748b" fontSize={12} />
          <YAxis
            stroke="#64748b"
            fontSize={12}
            tickFormatter={(v: number) => `${Math.floor(v / 60)}:${Math.round(v % 60).toString().padStart(2, "0")}`}
            domain={["dataMin - 20", "dataMax + 20"]}
          />
          <Tooltip
            contentStyle={{ background: "#0f172a", border: "1px solid #1e293b", borderRadius: 12 }}
            labelStyle={{ color: "#cbd5e1" }}
            formatter={(value: number) => [formatPace(value), "Pace"]}
          />
          <Line
            type="monotone"
            dataKey="pace"
            stroke="#f97316"
            strokeWidth={3}
            dot={{ r: 4, fill: "#f97316" }}
            activeDot={{ r: 6 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
