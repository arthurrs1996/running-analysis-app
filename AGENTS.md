# AGENTS.md

## Cursor Cloud specific instructions

This is a Next.js 15 (App Router) + React 19 + TypeScript app for logging and analyzing runs. Persistence is Prisma + SQLite (`prisma/dev.db`, git-ignored). Standard commands live in `package.json` scripts and `README.md` — refer to those rather than duplicating them.

Non-obvious notes:

- `npm install` runs `prisma generate` via the `postinstall` hook, so the Prisma client is regenerated automatically after dependency installs. If you change `prisma/schema.prisma`, run `npm run db:push` (or just restart `npm run dev`) to sync the SQLite schema.
- `npm run dev` runs `prisma db push` first via the `predev` hook, which creates `prisma/dev.db` if it is missing. A fresh checkout therefore needs no manual DB setup step before `npm run dev`.
- The SQLite DB is git-ignored and starts empty. Run `npm run seed` to insert sample runs (it is a no-op if runs already exist).
- The dev server runs on port 3000. The API lives under `/api/runs` (`GET`/`POST`) and `/api/runs/[id]` (`DELETE`); distances are stored in meters and durations in seconds, while the UI/API input uses kilometers and minutes.
