import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from mifitness_analyzer.core.models import Activity


class TestActivity(unittest.TestCase):

    def setUp(self):
        rome = ZoneInfo("Europe/Rome")

        self.valid_data = {
            "activity_id": "test_activity",
            "sport": "swimming",
            "start_time": datetime(2026, 12, 10, 12, 59, 56, tzinfo=rome),
            "end_time": datetime(2026, 12, 10, 13, 27, 34, tzinfo=rome),
            "duration_seconds": 1657,
            "distance_meters": 1200,
        }

    def test_valid_activity(self):
        activity = Activity(**self.valid_data)

        self.assertEqual(activity.sport, "swimming")
        self.assertEqual(activity.distance_meters, 1200)
        self.assertEqual(activity.duration_seconds, 1657)

    def test_timezone_is_preserved(self):
        activity = Activity(**self.valid_data)

        self.assertEqual(
            str(activity.start_time.tzinfo),
            "Europe/Rome"
        )

    def test_empty_activity_id(self):
        data = self.valid_data.copy()
        data["activity_id"] = ""

        with self.assertRaises(ValueError):
            Activity(**data)

    def test_negative_duration(self):
        data = self.valid_data.copy()
        data["duration_seconds"] = -1

        with self.assertRaises(ValueError):
            Activity(**data)

    def test_negative_distance(self):
        data = self.valid_data.copy()
        data["distance_meters"] = -1

        with self.assertRaises(ValueError):
            Activity(**data)


if __name__ == "__main__":
    unittest.main()