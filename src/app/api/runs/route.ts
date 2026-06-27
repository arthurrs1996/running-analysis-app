import { NextResponse } from "next/server";
import { prisma } from "@/lib/prisma";
import type { RunDTO } from "@/lib/format";

export const dynamic = "force-dynamic";

function toDTO(run: {
  id: string;
  date: Date;
  distance: number;
  duration: number;
  notes: string | null;
}): RunDTO {
  return {
    id: run.id,
    date: run.date.toISOString(),
    distance: run.distance,
    duration: run.duration,
    notes: run.notes,
  };
}

export async function GET() {
  const runs = await prisma.run.findMany({ orderBy: { date: "asc" } });
  return NextResponse.json(runs.map(toDTO));
}

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON body." }, { status: 400 });
  }

  const { date, distanceKm, durationMinutes, notes } = (body ?? {}) as {
    date?: string;
    distanceKm?: number;
    durationMinutes?: number;
    notes?: string;
  };

  const distance = Number(distanceKm) * 1000;
  const duration = Math.round(Number(durationMinutes) * 60);

  if (!date || Number.isNaN(Date.parse(date))) {
    return NextResponse.json({ error: "A valid date is required." }, { status: 400 });
  }
  if (!Number.isFinite(distance) || distance <= 0) {
    return NextResponse.json({ error: "Distance must be greater than 0." }, { status: 400 });
  }
  if (!Number.isFinite(duration) || duration <= 0) {
    return NextResponse.json({ error: "Duration must be greater than 0." }, { status: 400 });
  }

  const run = await prisma.run.create({
    data: {
      date: new Date(date),
      distance,
      duration,
      notes: notes?.trim() ? notes.trim() : null,
    },
  });

  return NextResponse.json(toDTO(run), { status: 201 });
}
