"use client";

import {
  formatDate,
  formatDistance,
  formatDuration,
  formatPace,
  paceSecondsPerKm,
  type RunDTO,
} from "@/lib/format";

export default function RunList({
  runs,
  onDelete,
}: {
  runs: RunDTO[];
  onDelete: (id: string) => void;
}) {
  if (runs.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-800 p-8 text-center text-slate-500">
        No runs logged yet.
      </div>
    );
  }

  const ordered = [...runs].reverse();

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-800">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-900/80 text-xs uppercase tracking-wider text-slate-400">
          <tr>
            <th className="px-4 py-3">Date</th>
            <th className="px-4 py-3">Distance</th>
            <th className="px-4 py-3">Duration</th>
            <th className="px-4 py-3">Pace</th>
            <th className="px-4 py-3">Notes</th>
            <th className="px-4 py-3" />
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800">
          {ordered.map((run) => (
            <tr key={run.id} className="bg-slate-900/30">
              <td className="px-4 py-3 font-medium text-slate-200">{formatDate(run.date)}</td>
              <td className="px-4 py-3">{formatDistance(run.distance)}</td>
              <td className="px-4 py-3">{formatDuration(run.duration)}</td>
              <td className="px-4 py-3 text-brand">{formatPace(paceSecondsPerKm(run.distance, run.duration))}</td>
              <td className="px-4 py-3 text-slate-400">{run.notes ?? "—"}</td>
              <td className="px-4 py-3 text-right">
                <button
                  onClick={() => onDelete(run.id)}
                  className="rounded-lg px-2 py-1 text-xs text-slate-400 transition hover:bg-red-500/10 hover:text-red-400"
                  aria-label="Delete run"
                >
                  Delete
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
