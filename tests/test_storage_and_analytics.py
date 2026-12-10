from __future__ import annotations

from datetime import datetime

import pytest

from running_analysis.analytics import activity_frame, weekly_summary
from running_analysis.models import Activity
from running_analysis.storage import ActivityStore


@pytest.fixture
def activity() -> Activity:
    return Activity(
        id="run-1",
        source="strava",
        external_id="123",
        name="Steady hour",
        sport="Run",
        start_time=datetime(2026, 6, 1, 7, 0),
        distance_m=10_000,
        moving_time_s=3_600,
        elapsed_time_s=3_660,
        elevation_gain_m=85,
        average_hr=150,
        max_hr=176,
        calories=720,
    )


def test_store_round_trip_and_upsert(tmp_path, activity: Activity) -> None:
    store = ActivityStore(tmp_path / "runs.db")

    assert store.upsert_activities([activity]) == 1
    assert store.count() == 1
    assert store.list_activities() == [activity]

    updated = Activity(
        **{
            **{
                field: getattr(activity, field)
                for field in activity.__dataclass_fields__
            },
            "name": "Updated steady hour",
        }
    )
    store.upsert_activities([updated])

    assert store.count() == 1
    assert store.list_activities()[0].name == "Updated steady hour"


def test_estimated_load_uses_heart_rate_zone(activity: Activity) -> None:
    frame = activity_frame([activity], max_heart_rate=200)

    assert frame.iloc[0]["distance_km"] == pytest.approx(10)
    assert frame.iloc[0]["pace_min_km"] == pytest.approx(6)
    assert frame.iloc[0]["intensity_zone"] == "Zone 3 · Steady"
    assert frame.iloc[0]["training_load"] == pytest.approx(180)


def test_weekly_summary_fills_missing_weeks(activity: Activity) -> None:
    later = Activity(
        **{
            **{
                field: getattr(activity, field)
                for field in activity.__dataclass_fields__
            },
            "id": "run-2",
            "external_id": "456",
            "start_time": datetime(2026, 6, 15, 7, 0),
        }
    )
    weekly = weekly_summary(activity_frame([activity, later]))

    assert len(weekly) == 3
    assert weekly.iloc[1]["runs"] == 0
    assert weekly["distance_km"].sum() == pytest.approx(20)
