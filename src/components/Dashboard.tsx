"use client";

import { useCallback, useEffect, useState } from "react";
import type { RunDTO } from "@/lib/format";
import RunForm, { type NewRunInput } from "./RunForm";
import RunList from "./RunList";
import StatsCards from "./StatsCards";
import PaceChart from "./PaceChart";

export default function Dashboard() {
  const [runs, setRuns] = useState<RunDTO[]>([]);
  const [loading, setLoading] = useState(true);

  const loadRuns = useCallback(async () => {
    const res = await fetch("/api/runs", { cache: "no-store" });
    if (!res.ok) throw new Error("Failed to load runs.");
    const data: RunDTO[] = await res.json();
    setRuns(data);
  }, []);

  useEffect(() => {
    loadRuns().finally(() => setLoading(false));
  }, [loadRuns]);

  const addRun = useCallback(
    async (input: NewRunInput) => {
      const res = await fetch("/api/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(input),
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.error ?? "Failed to save run.");
      }
      await loadRuns();
    },
    [loadRuns],
  );

  const deleteRun = useCallback(
    async (id: string) => {
      await fetch(`/api/runs/${id}`, { method: "DELETE" });
      await loadRuns();
    },
    [loadRuns],
  );

  return (
    <main className="mx-auto max-w-5xl px-4 py-10">
      <header className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight">
          <span className="text-brand">Running</span> Analysis
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Log your runs and track pace, distance, and trends over time.
        </p>
      </header>

      <section className="mb-8">
        <StatsCards runs={runs} />
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <RunForm onSubmit={addRun} />
        <PaceChart runs={runs} />
      </div>

      <section className="mt-8">
        <h2 className="mb-3 text-sm font-semibold text-slate-300">History</h2>
        {loading ? (
          <div className="rounded-2xl border border-slate-800 p-8 text-center text-slate-500">
            Loading…
          </div>
        ) : (
          <RunList runs={runs} onDelete={deleteRun} />
        )}
      </section>
    </main>
  );
}
