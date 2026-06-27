# running-analysis-app

A simple full-stack web app for logging runs and analyzing your pace, distance, and trends over time.

## Stack

- **Next.js 15** (App Router) + **React 19** + **TypeScript**
- **Tailwind CSS** for styling
- **Prisma** ORM with a **SQLite** database (local dev)
- **Recharts** for the pace-trend chart

## Features

- Log a run (date, distance, duration, optional notes)
- Automatic analytics: per-run pace, total distance, average pace, total time
- Pace-trend line chart
- Delete runs
- Data persisted to SQLite via Prisma

## Getting started

```bash
npm install        # installs deps and runs `prisma generate` (postinstall)
npm run dev        # syncs the SQLite schema (predev) then starts Next.js on :3000
```

Open http://localhost:3000.

Optional: seed sample runs with `npm run seed`.

## Scripts

| Script            | Description                                              |
| ----------------- | -------------------------------------------------------- |
| `npm run dev`     | Sync DB schema (`prisma db push`) and start the dev server |
| `npm run build`   | Generate Prisma client and build for production          |
| `npm run start`   | Run the production build                                 |
| `npm run lint`    | Run ESLint (Next.js config)                              |
| `npm run db:push` | Sync the Prisma schema to the SQLite database            |
| `npm run seed`    | Insert sample runs (no-op if data already exists)        |

## Configuration

The database URL is read from `.env` (`DATABASE_URL="file:./dev.db"`). The
`dev.db` SQLite file is created automatically and is git-ignored.
