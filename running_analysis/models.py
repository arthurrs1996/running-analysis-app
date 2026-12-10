from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256


@dataclass(frozen=True, slots=True)
class Activity:
    """A source-independent running activity."""

    id: str
    source: str
    external_id: str | None
    name: str
    sport: str
    start_time: datetime
    distance_m: float
    moving_time_s: float
    elapsed_time_s: float
    elevation_gain_m: float | None = None
    average_hr: float | None = None
    max_hr: float | None = None
    calories: float | None = None


def activity_id(
    source: str,
    external_id: str | None,
    start_time: datetime,
    distance_m: float,
) -> str:
    """Build a stable identifier so repeated imports update instead of duplicate."""

    identity = external_id or f"{start_time.isoformat()}:{round(distance_m, 1)}"
    return sha256(f"{source}:{identity}".encode()).hexdigest()[:24]
