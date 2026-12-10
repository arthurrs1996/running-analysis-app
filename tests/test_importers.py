from __future__ import annotations

import io
import json
import zipfile

import pytest

from running_analysis.importers import parse_export


def test_parses_strava_csv_and_skips_non_runs() -> None:
    csv_payload = """Activity ID,Activity Date,Activity Name,Activity Type,Moving Time,Elapsed Time,Distance,Elevation Gain,Average Heart Rate,Max Heart Rate,Calories
101,"Jun 01, 2026, 07:15:00 AM",Morning Run,Run,1800,1840,5000,42,148,171,390
102,"Jun 02, 2026, 07:15:00 AM",Lunch Ride,Ride,3600,3700,28000,180,142,169,710
"""

    result = parse_export("activities.csv", csv_payload.encode())

    assert result.sources == {"strava"}
    assert len(result.activities) == 1
    assert result.skipped_non_runs == 1
    activity = result.activities[0]
    assert activity.external_id == "101"
    assert activity.distance_m == 5_000
    assert activity.average_hr == 148


def test_parses_nested_garmin_summary_json() -> None:
    payload = {
        "summarizedActivitiesExport": [
            {
                "activityId": 501,
                "activityName": "Canal tempo",
                "activityType": {"typeKey": "running"},
                "startTimeLocal": "2026-06-03T18:05:00",
                "distance": 8_250.5,
                "duration": 2_580,
                "elapsedDuration": 2_640,
                "elevationGain": 31,
                "averageHR": 156,
                "maxHR": 178,
                "calories": 602,
            }
        ]
    }

    result = parse_export("summarizedActivities.json", json.dumps(payload).encode())

    assert result.sources == {"garmin"}
    assert len(result.activities) == 1
    activity = result.activities[0]
    assert activity.name == "Canal tempo"
    assert activity.distance_m == pytest.approx(8_250.5)
    assert activity.moving_time_s == 2_580


def test_reads_supported_summary_from_zip() -> None:
    csv_payload = """Activity ID,Activity Date,Activity Name,Activity Type,Moving Time,Distance
101,"Jun 01, 2026, 07:15:00 AM",Morning Run,Run,1800,5000
"""
    archive_buffer = io.BytesIO()
    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr("export/activities.csv", csv_payload)
        archive.writestr("export/readme.txt", "ignored")

    result = parse_export("strava-export.zip", archive_buffer.getvalue())

    assert len(result.activities) == 1
    assert result.activities[0].source == "strava"


def test_rejects_archive_without_activity_summary() -> None:
    archive_buffer = io.BytesIO()
    with zipfile.ZipFile(archive_buffer, "w") as archive:
        archive.writestr("readme.txt", "nothing to import")

    with pytest.raises(ValueError, match="No supported activity summary"):
        parse_export("empty.zip", archive_buffer.getvalue())
