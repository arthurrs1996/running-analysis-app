"use client";

import { computeStats, formatDistance, formatDuration, formatPace, type RunDTO } from "@/lib/format";

function Card({ label, value, accent }: { label: string; value: string; accent?: boolean }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
      <div className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</div>
      <div className={`mt-2 text-2xl font-bold ${accent ? "text-brand" : "text-slate-100"}`}>
        {value}
      </div>
    </div>
  );
}

export default function StatsCards({ runs }: { runs: RunDTO[] }) {
  const stats = computeStats(runs);
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <Card label="Total runs" value={stats.totalRuns.toString()} />
      <Card label="Total distance" value={formatDistance(stats.totalDistance)} accent />
      <Card label="Avg pace" value={formatPace(stats.avgPace)} accent />
      <Card label="Total time" value={formatDuration(stats.totalDuration)} />
    </div>
  );
}
