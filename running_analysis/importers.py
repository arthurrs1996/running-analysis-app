from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import PurePosixPath
from typing import Any, Iterable

from .models import Activity, activity_id

MAX_UPLOAD_BYTES = 64 * 1024 * 1024
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
MAX_ARCHIVE_FILES = 10_000
RUN_TYPES = {
    "run",
    "running",
    "trailrun",
    "trailrunning",
    "treadmill",
    "treadmillrunning",
    "virtualrun",
    "indoorrunning",
}


@dataclass(slots=True)
class ImportResult:
    activities: list[Activity] = field(default_factory=list)
    sources: set[str] = field(default_factory=set)
    skipped_non_runs: int = 0
    warnings: list[str] = field(default_factory=list)


def parse_export(filename: str, payload: bytes) -> ImportResult:
    """Parse a Strava/Garmin export without extracting files to disk."""

    if len(payload) > MAX_UPLOAD_BYTES:
        raise ValueError("The upload is larger than the 64 MB safety limit.")

    suffix = PurePosixPath(filename).suffix.lower()
    if suffix == ".zip":
        return _parse_zip(payload)
    if suffix == ".csv":
        return _parse_csv(payload)
    if suffix == ".json":
        return _parse_garmin_json(payload)
    raise ValueError("Use a .zip, .csv, or .json export.")


def _parse_zip(payload: bytes) -> ImportResult:
    try:
        archive = zipfile.ZipFile(io.BytesIO(payload))
    except zipfile.BadZipFile as exc:
        raise ValueError("This file is not a valid ZIP archive.") from exc

    members = [member for member in archive.infolist() if not member.is_dir()]
    if len(members) > MAX_ARCHIVE_FILES:
        raise ValueError("The archive contains too many files to inspect safely.")
    if sum(member.file_size for member in members) > MAX_ARCHIVE_BYTES:
        raise ValueError("The uncompressed archive exceeds the 256 MB safety limit.")

    results: list[ImportResult] = []
    for member in members:
        basename = PurePosixPath(member.filename).name.lower()
        if basename == "activities.csv":
            results.append(_parse_csv(archive.read(member)))
        elif "summarizedactivities" in basename and basename.endswith(".json"):
            results.append(_parse_garmin_json(archive.read(member)))

    if not results:
        raise ValueError(
            "No supported activity summary was found. Expected Strava's "
            "activities.csv or Garmin's summarizedActivities.json."
        )
    return _merge_results(results)


def _parse_csv(payload: bytes) -> ImportResult:
    text = _decode_text(payload)
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("The CSV has no header row.")

    normalized_fields = {_key(field) for field in reader.fieldnames}
    if "activitydate" in normalized_fields or "filename" in normalized_fields:
        source = "strava"
    elif "activitytype" in normalized_fields and "date" in normalized_fields:
        source = "garmin"
    else:
        source = "csv"

    result = ImportResult(sources={source})
    for row_number, raw_row in enumerate(reader, start=2):
        row = {_key(key): value for key, value in raw_row.items() if key}
        try:
            activity = _activity_from_row(row, source)
        except (TypeError, ValueError) as exc:
            result.warnings.append(f"Skipped CSV row {row_number}: {exc}")
            continue
        if activity is None:
            result.skipped_non_runs += 1
        else:
            result.activities.append(activity)

    if not result.activities and not result.warnings:
        result.warnings.append("The CSV did not contain running activities.")
    return result


def _activity_from_row(row: dict[str, Any], source: str) -> Activity | None:
    sport = _string_value(row, "activitytype", "sport", "type") or "run"
    if not _is_running(sport):
        return None

    started = _parse_datetime(
        _value(row, "activitydate", "starttimelocal", "starttime", "date")
    )
    external_id = _string_value(row, "activityid", "id")
    distance_key = "distancekm" if "distancekm" in row else "distance"
    distance = _float_value(row.get(distance_key))
    if distance_key == "distancekm":
        distance *= 1_000
    elif source != "strava" and 0 < distance < 500:
        # Garmin's web CSV uses the account's display unit; metric exports are km.
        distance *= 1_000

    moving = _duration_value(
        _value(row, "movingtime", "duration", "time", "elapsedtime")
    )
    elapsed = _duration_value(
        _value(row, "elapsedtime", "elapsedduration", "duration", "time")
    )
    if moving <= 0:
        moving = elapsed
    if elapsed <= 0:
        elapsed = moving

    name = _string_value(row, "activityname", "title", "name") or "Untitled run"
    return Activity(
        id=activity_id(source, external_id, started, distance),
        source=source,
        external_id=external_id,
        name=name,
        sport=_display_sport(sport),
        start_time=started,
        distance_m=max(distance, 0),
        moving_time_s=max(moving, 0),
        elapsed_time_s=max(elapsed, 0),
        elevation_gain_m=_optional_float(
            _value(row, "elevationgain", "totalascent", "elevationgainmeters")
        ),
        average_hr=_optional_float(
            _value(row, "averageheartrate", "averagehr", "avgheartrate")
        ),
        max_hr=_optional_float(_value(row, "maxheartrate", "maxhr")),
        calories=_optional_float(_value(row, "calories")),
    )


def _parse_garmin_json(payload: bytes) -> ImportResult:
    try:
        document = json.loads(_decode_text(payload))
    except json.JSONDecodeError as exc:
        raise ValueError("The Garmin JSON could not be decoded.") from exc

    result = ImportResult(sources={"garmin"})
    found = False
    for raw in _walk_activity_objects(document):
        found = True
        row = {_key(key): value for key, value in raw.items()}
        sport = _nested_string(
            _value(row, "activitytype", "sporttype", "activitytypekey", "type")
        ) or "run"
        if not _is_running(sport):
            result.skipped_non_runs += 1
            continue
        try:
            started = _parse_datetime(
                _value(row, "starttimelocal", "starttimegmt", "starttime")
            )
            external_id = _string_value(row, "activityid", "id")
            distance = _float_value(_value(row, "distance", "distancemeters"))
            moving = _duration_value(
                _value(row, "movingduration", "duration", "elapsedduration")
            )
            elapsed = _duration_value(
                _value(row, "elapseduration", "elapsedduration", "duration")
            )
            if moving <= 0:
                moving = elapsed
            if elapsed <= 0:
                elapsed = moving
            name = (
                _string_value(row, "activityname", "name", "title")
                or "Garmin run"
            )
            result.activities.append(
                Activity(
                    id=activity_id("garmin", external_id, started, distance),
                    source="garmin",
                    external_id=external_id,
                    name=name,
                    sport=_display_sport(sport),
                    start_time=started,
                    distance_m=max(distance, 0),
                    moving_time_s=max(moving, 0),
                    elapsed_time_s=max(elapsed, 0),
                    elevation_gain_m=_optional_float(
                        _value(row, "elevationgain", "totalascent")
                    ),
                    average_hr=_optional_float(
                        _value(row, "averagehr", "averageheartrate")
                    ),
                    max_hr=_optional_float(_value(row, "maxhr", "maxheartrate")),
                    calories=_optional_float(_value(row, "calories")),
                )
            )
        except (TypeError, ValueError) as exc:
            result.warnings.append(f"Skipped a Garmin activity: {exc}")

    if not found:
        result.warnings.append("No Garmin activity summaries were found in the JSON.")
    return result


def _walk_activity_objects(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, dict):
        keys = {_key(key) for key in value}
        has_id = "activityid" in keys or "id" in keys
        has_start = bool(
            {"starttimelocal", "starttimegmt", "starttime"} & keys
        )
        if has_id and has_start:
            yield value
            return
        for child in value.values():
            yield from _walk_activity_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_activity_objects(child)


def _merge_results(results: list[ImportResult]) -> ImportResult:
    merged = ImportResult()
    by_id: dict[str, Activity] = {}
    for result in results:
        by_id.update({activity.id: activity for activity in result.activities})
        merged.sources.update(result.sources)
        merged.skipped_non_runs += result.skipped_non_runs
        merged.warnings.extend(result.warnings)
    merged.activities = list(by_id.values())
    return merged


def _decode_text(payload: bytes) -> str:
    try:
        return payload.decode("utf-8-sig")
    except UnicodeDecodeError:
        return payload.decode("latin-1")


def _key(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def _value(row: dict[str, Any], *names: str) -> Any:
    for name in names:
        value = row.get(name)
        if value not in (None, ""):
            return value
    return None


def _string_value(row: dict[str, Any], *names: str) -> str | None:
    value = _value(row, *names)
    if value in (None, ""):
        return None
    return str(value).strip()


def _nested_string(value: Any) -> str | None:
    if isinstance(value, dict):
        normalized = {_key(key): child for key, child in value.items()}
        return _string_value(normalized, "typekey", "key", "name")
    if value in (None, ""):
        return None
    return str(value)


def _float_value(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).strip().replace("\u00a0", "").replace(" ", "")
    if cleaned.count(",") == 1 and "." not in cleaned:
        cleaned = cleaned.replace(",", ".")
    else:
        cleaned = cleaned.replace(",", "")
    return float(cleaned)


def _optional_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        parsed = _float_value(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _duration_value(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    if isinstance(value, (int, float)):
        duration = float(value)
    else:
        text = str(value).strip()
        if ":" not in text:
            duration = _float_value(text)
        else:
            parts = [float(part) for part in text.split(":")]
            if len(parts) == 3:
                duration = parts[0] * 3600 + parts[1] * 60 + parts[2]
            elif len(parts) == 2:
                duration = parts[0] * 60 + parts[1]
            else:
                raise ValueError(f"Unrecognized duration: {text}")
    if duration > 7 * 24 * 3600:
        duration /= 1_000
    return duration


def _parse_datetime(value: Any) -> datetime:
    if value in (None, ""):
        raise ValueError("missing activity date")
    text = str(value).strip()
    iso_text = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        return datetime.fromisoformat(iso_text)
    except ValueError:
        pass

    formats = (
        "%b %d, %Y, %I:%M:%S %p",
        "%b %d, %Y, %H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %I:%M:%S %p",
        "%m/%d/%Y %H:%M",
        "%d/%m/%Y %H:%M",
    )
    for date_format in formats:
        try:
            return datetime.strptime(text, date_format)
        except ValueError:
            continue
    raise ValueError(f"unrecognized activity date: {text}")


def _is_running(sport: str) -> bool:
    return _key(sport) in RUN_TYPES


def _display_sport(sport: str) -> str:
    normalized = _key(sport)
    if "trail" in normalized:
        return "Trail run"
    if "treadmill" in normalized or "indoor" in normalized:
        return "Treadmill"
    if "virtual" in normalized:
        return "Virtual run"
    return "Run"
