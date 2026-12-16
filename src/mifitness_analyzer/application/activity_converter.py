from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from mifitness_analyzer.core.models import Activity


def convert_activity(source) -> Activity:
    """Convert a Mi Fitness activity model to the internal model."""
    raw_record = source.raw_record or {}
    report = source.raw_report or {}

    zone_name = raw_record.get("zone_name")
    if zone_name:
        tz = ZoneInfo(zone_name)
    elif raw_record.get("zone_offset") is not None:
        tz = timezone(timedelta(seconds=int(raw_record["zone_offset"])))
    else:
        tz = timezone.utc

    return Activity(
        activity_id=source.activity_id,
        sport=source.category or source.key,
        start_time=datetime.fromtimestamp(source.start_time, tz),
        end_time=datetime.fromtimestamp(source.end_time, tz),
        duration_seconds=source.duration_seconds,
        distance_meters=source.distance_meters,
        calories=source.calories,
        avg_heart_rate=report.get("avg_hrm"),
        min_heart_rate=report.get("min_hrm"),
        max_heart_rate=report.get("max_hrm"),
        metadata={
            "title": source.title,
            "source_category": source.category,
            "sport_type": source.sport_type,
            "key": source.key,
            "steps": source.steps,
            "sync_state": source.sync_state,
            "raw_report": report,
            "raw_record": raw_record,
        },
    )
