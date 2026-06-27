"use client";

import { useState } from "react";

export interface NewRunInput {
  date: string;
  distanceKm: number;
  durationMinutes: number;
  notes: string;
}

export default function RunForm({
  onSubmit,
}: {
  onSubmit: (input: NewRunInput) => Promise<void>;
}) {
  const today = new Date().toISOString().slice(0, 10);
  const [date, setDate] = useState(today);
  const [distanceKm, setDistanceKm] = useState("");
  const [durationMinutes, setDurationMinutes] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    const distance = parseFloat(distanceKm);
    const duration = parseFloat(durationMinutes);
    if (!Number.isFinite(distance) || distance <= 0) {
      setError("Enter a distance greater than 0.");
      return;
    }
    if (!Number.isFinite(duration) || duration <= 0) {
      setError("Enter a duration greater than 0.");
      return;
    }

    setSubmitting(true);
    try {
      await onSubmit({ date, distanceKm: distance, durationMinutes: duration, notes });
      setDistanceKm("");
      setDurationMinutes("");
      setNotes("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setSubmitting(false);
    }
  }

  const inputClass =
    "w-full rounded-xl border border-slate-800 bg-slate-950 px-3 py-2 text-sm text-slate-100 outline-none transition focus:border-brand";

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5"
    >
      <h2 className="mb-4 text-sm font-semibold text-slate-300">Log a run</h2>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <label className="block">
          <span className="mb-1 block text-xs text-slate-400">Date</span>
          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className={inputClass}
            required
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-xs text-slate-400">Distance (km)</span>
          <input
            type="number"
            step="0.01"
            min="0"
            inputMode="decimal"
            placeholder="5.0"
            value={distanceKm}
            onChange={(e) => setDistanceKm(e.target.value)}
            className={inputClass}
            required
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-xs text-slate-400">Duration (minutes)</span>
          <input
            type="number"
            step="0.1"
            min="0"
            inputMode="decimal"
            placeholder="27.5"
            value={durationMinutes}
            onChange={(e) => setDurationMinutes(e.target.value)}
            className={inputClass}
            required
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-xs text-slate-400">Notes (optional)</span>
          <input
            type="text"
            placeholder="Easy morning run"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            className={inputClass}
          />
        </label>
      </div>

      {error && <p className="mt-3 text-sm text-red-400">{error}</p>}

      <button
        type="submit"
        disabled={submitting}
        className="mt-4 w-full rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-60"
      >
        {submitting ? "Saving…" : "Add run"}
      </button>
    </form>
  );
}
