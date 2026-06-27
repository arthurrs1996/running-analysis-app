export interface RunDTO {
  id: string;
  date: string;
  distance: number; // meters
  duration: number; // seconds
  notes: string | null;
}

/** Pace in seconds per kilometer. Returns null when distance is zero. */
export function paceSecondsPerKm(distanceMeters: number, durationSeconds: number): number | null {
  if (distanceMeters <= 0) return null;
  const km = distanceMeters / 1000;
  return durationSeconds / km;
}

/** Speed in kilometers per hour. */
export function speedKmh(distanceMeters: number, durationSeconds: number): number {
  if (durationSeconds <= 0) return 0;
  const km = distanceMeters / 1000;
  return km / (durationSeconds / 3600);
}

export function formatPace(secondsPerKm: number | null): string {
  if (secondsPerKm == null || !Number.isFinite(secondsPerKm)) return "—";
  const mins = Math.floor(secondsPerKm / 60);
  const secs = Math.round(secondsPerKm % 60);
  const paddedSecs = secs.toString().padStart(2, "0");
  return `${mins}:${paddedSecs} /km`;
}

export function formatDuration(totalSeconds: number): string {
  const hrs = Math.floor(totalSeconds / 3600);
  const mins = Math.floor((totalSeconds % 3600) / 60);
  const secs = Math.round(totalSeconds % 60);
  if (hrs > 0) {
    return `${hrs}h ${mins.toString().padStart(2, "0")}m ${secs.toString().padStart(2, "0")}s`;
  }
  return `${mins}m ${secs.toString().padStart(2, "0")}s`;
}

export function formatDistance(meters: number): string {
  return `${(meters / 1000).toFixed(2)} km`;
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
  });
}

export interface RunStats {
  totalRuns: number;
  totalDistance: number; // meters
  totalDuration: number; // seconds
  avgPace: number | null; // seconds per km
  longestRun: number; // meters
}

export function computeStats(runs: RunDTO[]): RunStats {
  const totalDistance = runs.reduce((sum, r) => sum + r.distance, 0);
  const totalDuration = runs.reduce((sum, r) => sum + r.duration, 0);
  const longestRun = runs.reduce((max, r) => Math.max(max, r.distance), 0);
  return {
    totalRuns: runs.length,
    totalDistance,
    totalDuration,
    avgPace: paceSecondsPerKm(totalDistance, totalDuration),
    longestRun,
  };
}
