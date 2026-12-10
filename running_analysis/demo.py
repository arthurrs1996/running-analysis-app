from __future__ import annotations

import random
from datetime import datetime, timedelta

from .models import Activity, activity_id


def demo_activities(weeks: int = 16) -> list[Activity]:
    """Generate deterministic, realistic runs for the empty-state dashboard."""

    randomizer = random.Random(42)
    now = datetime.now()
    today = now.replace(hour=7, minute=0, second=0, microsecond=0)
    monday = today - timedelta(days=today.weekday())
    activities: list[Activity] = []

    sessions = [
        (1, "Easy morning run", 7.0, 5.85, 137, "Run"),
        (3, "Tempo progression", 9.5, 5.05, 158, "Run"),
        (5, "Recovery run", 5.5, 6.15, 130, "Run"),
        (6, "Sunday long run", 15.0, 5.65, 148, "Trail run"),
    ]

    for week_index in range(weeks):
        week_start = monday - timedelta(weeks=weeks - 1 - week_index)
        progression = 0.88 + week_index * 0.012
        recovery_week = week_index in {4, 9, 14}
        for day, name, base_distance, pace, heart_rate, sport in sessions:
            distance = base_distance * progression
            if recovery_week:
                distance *= 0.72
            distance *= randomizer.uniform(0.94, 1.06)
            adjusted_pace = pace * randomizer.uniform(0.97, 1.03)
            duration_seconds = distance * adjusted_pace * 60
            started = week_start + timedelta(days=day)
            if started > now:
                continue
            external_id = f"demo-{week_index}-{day}"
            activities.append(
                Activity(
                    id=activity_id(
                        "demo", external_id, started, distance * 1_000
                    ),
                    source="demo",
                    external_id=external_id,
                    name=name,
                    sport=sport,
                    start_time=started,
                    distance_m=distance * 1_000,
                    moving_time_s=duration_seconds,
                    elapsed_time_s=duration_seconds + randomizer.randint(30, 240),
                    elevation_gain_m=(
                        distance * randomizer.uniform(14, 24)
                        if sport == "Trail run"
                        else distance * randomizer.uniform(4, 10)
                    ),
                    average_hr=heart_rate + randomizer.randint(-4, 4),
                    max_hr=heart_rate + randomizer.randint(18, 30),
                    calories=duration_seconds / 60 * randomizer.uniform(9, 12),
                )
            )
    return activities
