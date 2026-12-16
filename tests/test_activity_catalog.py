import unittest
from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from mifitness_analyzer.application.activity_catalog import ActivityCatalog
from mifitness_analyzer.core.date_utils import get_day_timestamp_range


def source(activity_id, start_time):
    return SimpleNamespace(
        activity_id=activity_id,
        category="swimming",
        key="swim",
        start_time=start_time,
        end_time=start_time + 600,
        duration_seconds=600,
        distance_meters=400,
        calories=100,
        raw_record={"zone_name": "Europe/Rome"},
        raw_report={},
        title="Swim",
        sport_type=9,
        steps=0,
        sync_state="synced",
    )


class TestActivityCatalog(unittest.TestCase):
    def test_loads_converts_deduplicates_and_sorts_daily_activities(self):
        day = date(2026, 12, 10)
        first = int(datetime(2026, 12, 10, 8, tzinfo=ZoneInfo("Europe/Rome")).timestamp())
        second = int(datetime(2026, 12, 10, 7, tzinfo=ZoneInfo("Europe/Rome")).timestamp())
        client = Mock()
        client.list_activities.return_value = [
            source("later", first),
            source("earlier", second),
            source("later", first),
        ]

        activities = ActivityCatalog(client).for_date(day, category="swimming")

        self.assertEqual([activity.activity_id for activity in activities], ["earlier", "later"])
        start, end = get_day_timestamp_range(day)
        client.list_activities.assert_called_once_with(
            start_time=start,
            end_time=end,
            limit=100,
            category="swimming",
        )

    def test_excludes_activities_outside_requested_local_date(self):
        day = date(2026, 12, 10)
        next_day = int(datetime(2026, 12, 11, 0, 5, tzinfo=ZoneInfo("Europe/Rome")).timestamp())
        client = Mock()
        client.list_activities.return_value = [source("next-day", next_day)]

        self.assertEqual(ActivityCatalog(client).for_date(day), [])


if __name__ == "__main__":
    unittest.main()
