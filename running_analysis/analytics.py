from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import Iterable

import pandas as pd

from .models import Activity

ZONE_LABELS = [
    "Zone 1 · Easy",
    "Zone 2 · Aerobic",
    "Zone 3 · Steady",
    "Zone 4 · Threshold",
    "Zone 5 · Hard",
]


def activity_frame(
    activities: Iterable[Activity], max_heart_rate: int = 190
) -> pd.DataFrame:
    rows = [asdict(activity) for activity in activities]
    if not rows:
        return _empty_frame()

    frame = pd.DataFrame(rows)
    frame["start_time"] = pd.to_datetime(
        frame["start_time"], errors="coerce", utc=True
    ).dt.tz_convert(None)
    frame = frame.dropna(subset=["start_time"]).copy()
    frame["distance_km"] = frame["distance_m"].fillna(0) / 1_000
    frame["duration_min"] = frame["moving_time_s"].fillna(0) / 60
    frame["pace_min_km"] = (
        frame["duration_min"] / frame["distance_km"].where(frame["distance_km"] > 0)
    )
    frame["hr_percent"] = (
        pd.to_numeric(frame["average_hr"], errors="coerce") / max_heart_rate * 100
    )
    frame["intensity_zone"] = pd.cut(
        frame["hr_percent"],
        bins=[-float("inf"), 60, 70, 80, 90, float("inf")],
        labels=ZONE_LABELS,
        right=False,
    )
    frame["intensity_zone"] = frame["intensity_zone"].astype("object")
    frame.loc[frame["average_hr"].isna(), "intensity_zone"] = "No HR data"
    weight_map = {
        "Zone 1 · Easy": 1.0,
        "Zone 2 · Aerobic": 2.0,
        "Zone 3 · Steady": 3.0,
        "Zone 4 · Threshold": 4.0,
        "Zone 5 · Hard": 5.0,
        "No HR data": 1.0,
    }
    frame["intensity_weight"] = frame["intensity_zone"].map(weight_map).astype(float)
    frame["training_load"] = frame["duration_min"] * frame["intensity_weight"]
    frame["week"] = (
        frame["start_time"]
        - pd.to_timedelta(frame["start_time"].dt.day_of_week, unit="D")
    ).dt.normalize()
    return frame.sort_values("start_time", ascending=False).reset_index(drop=True)


def filter_recent(frame: pd.DataFrame, weeks: int) -> pd.DataFrame:
    if frame.empty:
        return frame.copy()
    newest = frame["start_time"].max().normalize()
    today = pd.Timestamp(datetime.now()).normalize()
    anchor = today if newest >= today - pd.Timedelta(days=14) else newest
    anchor_week = anchor - pd.Timedelta(days=anchor.day_of_week)
    cutoff = anchor_week - pd.Timedelta(weeks=weeks - 1)
    return frame.loc[frame["start_time"] >= cutoff].copy()


def weekly_summary(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(
            columns=[
                "week",
                "distance_km",
                "duration_min",
                "training_load",
                "runs",
                "average_hr",
                "four_week_load",
                "load_ratio",
            ]
        )

    weekly = (
        frame.groupby("week", as_index=False, observed=True)
        .agg(
            distance_km=("distance_km", "sum"),
            duration_min=("duration_min", "sum"),
            training_load=("training_load", "sum"),
            runs=("id", "count"),
            average_hr=("average_hr", "mean"),
        )
        .sort_values("week")
    )
    all_weeks = pd.date_range(weekly["week"].min(), weekly["week"].max(), freq="W-MON")
    weekly = (
        weekly.set_index("week")
        .reindex(all_weeks)
        .rename_axis("week")
        .reset_index()
    )
    for column in ("distance_km", "duration_min", "training_load", "runs"):
        weekly[column] = weekly[column].fillna(0)
    weekly["four_week_load"] = (
        weekly["training_load"].shift(1).rolling(4, min_periods=2).mean()
    )
    weekly["load_ratio"] = (
        weekly["training_load"]
        / weekly["four_week_load"].where(weekly["four_week_load"] > 0)
    )
    return weekly


def window_metrics(frame: pd.DataFrame) -> dict[str, float | bool | str]:
    if frame.empty:
        return {
            "distance": 0.0,
            "distance_delta": 0.0,
            "runs": 0,
            "runs_delta": 0.0,
            "hours": 0.0,
            "hours_delta": 0.0,
            "load": 0.0,
            "load_delta": 0.0,
            "historical": False,
            "label": "Last 7 days",
        }

    newest = frame["start_time"].max().normalize()
    today = pd.Timestamp(datetime.now()).normalize()
    historical = newest < today - pd.Timedelta(days=14)
    end = newest + pd.Timedelta(days=1) if historical else today + pd.Timedelta(days=1)
    current_start = end - pd.Timedelta(days=7)
    previous_start = current_start - pd.Timedelta(days=7)
    current = frame.loc[
        (frame["start_time"] >= current_start) & (frame["start_time"] < end)
    ]
    previous = frame.loc[
        (frame["start_time"] >= previous_start)
        & (frame["start_time"] < current_start)
    ]

    def total(data: pd.DataFrame, column: str) -> float:
        return float(data[column].sum()) if not data.empty else 0.0

    def delta(current_value: float, previous_value: float) -> float:
        if previous_value == 0:
            return 0.0
        return (current_value - previous_value) / previous_value * 100

    current_distance = total(current, "distance_km")
    previous_distance = total(previous, "distance_km")
    current_hours = total(current, "duration_min") / 60
    previous_hours = total(previous, "duration_min") / 60
    current_load = total(current, "training_load")
    previous_load = total(previous, "training_load")
    current_runs = len(current)
    previous_runs = len(previous)
    return {
        "distance": current_distance,
        "distance_delta": delta(current_distance, previous_distance),
        "runs": current_runs,
        "runs_delta": delta(float(current_runs), float(previous_runs)),
        "hours": current_hours,
        "hours_delta": delta(current_hours, previous_hours),
        "load": current_load,
        "load_delta": delta(current_load, previous_load),
        "historical": historical,
        "label": "Latest 7 days in export" if historical else "Last 7 days",
    }


def format_pace(minutes_per_km: float | None) -> str:
    if minutes_per_km is None or pd.isna(minutes_per_km) or minutes_per_km <= 0:
        return "—"
    whole_minutes = int(minutes_per_km)
    seconds = round((minutes_per_km - whole_minutes) * 60)
    if seconds == 60:
        whole_minutes += 1
        seconds = 0
    return f"{whole_minutes}:{seconds:02d} /km"


def _empty_frame() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "id",
            "source",
            "external_id",
            "name",
            "sport",
            "start_time",
            "distance_m",
            "moving_time_s",
            "elapsed_time_s",
            "elevation_gain_m",
            "average_hr",
            "max_hr",
            "calories",
            "distance_km",
            "duration_min",
            "pace_min_km",
            "hr_percent",
            "intensity_zone",
            "intensity_weight",
            "training_load",
            "week",
        ]
    )
