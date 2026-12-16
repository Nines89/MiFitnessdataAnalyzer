from datetime import date

from mifitness_analyzer.application.activity_converter import convert_activity
from mifitness_analyzer.core.date_utils import get_day_timestamp_range
from mifitness_analyzer.core.models import Activity


class ActivityCatalog:
    """Loads activities for application use cases."""

    def __init__(self, client):
        self._client = client
        self._source_by_id = {}

    def for_date(
        self,
        target_date: date,
        *,
        limit: int = 100,
        category: str | None = None,
    ) -> list[Activity]:
        start_time, end_time = get_day_timestamp_range(target_date)
        source_activities = self._client.list_activities(
            start_time=start_time,
            end_time=end_time,
            limit=limit,
            category=category,
        )

        activities_by_id: dict[str, Activity] = {}
        self._source_by_id = {}
        for source in source_activities:
            activity = convert_activity(source)
            if activity.start_time.date() == target_date:
                if activity.activity_id not in activities_by_id:
                    activities_by_id[activity.activity_id] = activity
                    self._source_by_id[activity.activity_id] = source

        return sorted(
            activities_by_id.values(),
            key=lambda activity: activity.start_time,
        )

    def source_for(self, activity_id: str):
        """Returns the provider model needed by subsequent use cases."""
        try:
            return self._source_by_id[activity_id]
        except KeyError as exc:
            raise KeyError(f"Activity not loaded: {activity_id}") from exc
