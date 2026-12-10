from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .models import Activity

DEFAULT_DB_PATH = Path(".data/running_analysis.db")


class ActivityStore:
    """Small SQLite repository for local, durable activity storage."""

    def __init__(self, path: str | Path | None = None) -> None:
        configured = path or os.getenv("RUNNING_ANALYSIS_DB") or DEFAULT_DB_PATH
        self.path = Path(configured)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = NORMAL")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS activities (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    external_id TEXT,
                    name TEXT NOT NULL,
                    sport TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    distance_m REAL NOT NULL,
                    moving_time_s REAL NOT NULL,
                    elapsed_time_s REAL NOT NULL,
                    elevation_gain_m REAL,
                    average_hr REAL,
                    max_hr REAL,
                    calories REAL,
                    imported_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_activities_start_time
                    ON activities(start_time DESC);

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )

    def upsert_activities(self, activities: Iterable[Activity]) -> int:
        unique = {activity.id: activity for activity in activities}
        imported_at = datetime.now(timezone.utc).isoformat()
        rows = [
            (
                activity.id,
                activity.source,
                activity.external_id,
                activity.name,
                activity.sport,
                activity.start_time.isoformat(),
                activity.distance_m,
                activity.moving_time_s,
                activity.elapsed_time_s,
                activity.elevation_gain_m,
                activity.average_hr,
                activity.max_hr,
                activity.calories,
                imported_at,
            )
            for activity in unique.values()
        ]
        if not rows:
            return 0

        with self._connect() as connection:
            connection.executemany(
                """
                INSERT INTO activities (
                    id, source, external_id, name, sport, start_time,
                    distance_m, moving_time_s, elapsed_time_s,
                    elevation_gain_m, average_hr, max_hr, calories, imported_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    sport = excluded.sport,
                    start_time = excluded.start_time,
                    distance_m = excluded.distance_m,
                    moving_time_s = excluded.moving_time_s,
                    elapsed_time_s = excluded.elapsed_time_s,
                    elevation_gain_m = excluded.elevation_gain_m,
                    average_hr = excluded.average_hr,
                    max_hr = excluded.max_hr,
                    calories = excluded.calories,
                    imported_at = excluded.imported_at
                """,
                rows,
            )
        return len(rows)

    def list_activities(self) -> list[Activity]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM activities ORDER BY start_time DESC"
            ).fetchall()
        return [
            Activity(
                id=row["id"],
                source=row["source"],
                external_id=row["external_id"],
                name=row["name"],
                sport=row["sport"],
                start_time=datetime.fromisoformat(row["start_time"]),
                distance_m=row["distance_m"],
                moving_time_s=row["moving_time_s"],
                elapsed_time_s=row["elapsed_time_s"],
                elevation_gain_m=row["elevation_gain_m"],
                average_hr=row["average_hr"],
                max_hr=row["max_hr"],
                calories=row["calories"],
            )
            for row in rows
        ]

    def count(self) -> int:
        with self._connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS count FROM activities").fetchone()
        return int(row["count"])

    def clear(self) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM activities")

    def get_setting(self, key: str, default: str) -> str:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT value FROM settings WHERE key = ?", (key,)
            ).fetchone()
        return str(row["value"]) if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO settings(key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )
