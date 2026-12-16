import unittest
from datetime import datetime, date
from zoneinfo import ZoneInfo

from mifitness_analyzer.core.models import Activity
from mifitness_analyzer.core.activity_manager import ActivityManager



class TestActivityManager(unittest.TestCase):

    def setUp(self):
        rome = ZoneInfo("Europe/Rome")

        self.manager = ActivityManager()

        self.activity1 = Activity(
            activity_id="swim_001",
            sport="swimming",
            start_time=datetime(2026, 12, 10, 12, 0, tzinfo=rome),
            end_time=datetime(2026, 12, 10, 12, 30, tzinfo=rome),
            duration_seconds=1800,
            distance_meters=1200,
        )

        self.activity2 = Activity(
            activity_id="run_001",
            sport="running",
            start_time=datetime(2026, 12, 11, 8, 0, tzinfo=rome),
            end_time=datetime(2026, 12, 11, 8, 30, tzinfo=rome),
            duration_seconds=1800,
            distance_meters=5000,
        )

    def test_add_activity(self):
        self.manager.add_activity(self.activity1)

        self.assertEqual(len(self.manager), 1)

    def test_get_activity(self):
        self.manager.add_activity(self.activity1)

        result = self.manager.get_activity("swim_001")

        self.assertIs(result, self.activity1)

    def test_missing_activity(self):
        self.assertIsNone(self.manager.get_activity("unknown"))

    def test_duplicate_activity(self):
        self.manager.add_activity(self.activity1)

        with self.assertRaises(ValueError):
            self.manager.add_activity(self.activity1)

    def test_filter_by_date(self):
        self.manager.add_activity(self.activity1)
        self.manager.add_activity(self.activity2)

        result = self.manager.get_activities_by_date(
            date(2026, 12, 10)
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].activity_id, "swim_001")

    def test_all_activities_sorted(self):
        self.manager.add_activity(self.activity2)
        self.manager.add_activity(self.activity1)

        result = self.manager.get_all_activities()

        self.assertEqual(result[0].activity_id, "swim_001")
        self.assertEqual(result[1].activity_id, "run_001")

if __name__ == "__main__":
    unittest.main()
