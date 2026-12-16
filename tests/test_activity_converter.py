import unittest
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from mifitness_analyzer.application.activity_converter import convert_activity


def source_activity(*, raw_record=None, category="swimming", key="swim"):
    return SimpleNamespace(
        activity_id="activity-1",
        category=category,
        key=key,
        start_time=1796903996,
        end_time=1796904056,
        duration_seconds=60,
        distance_meters=25,
        calories=4,
        raw_record=raw_record,
        raw_report={"avg_hrm": 120, "min_hrm": 90, "max_hrm": 150},
        title="Morning swim",
        sport_type=9,
        steps=0,
        sync_state="synced",
    )


class TestConvertActivity(unittest.TestCase):
    def test_uses_named_timezone_and_maps_common_fields(self):
        raw_record = {"zone_name": "Europe/Rome"}
        activity = convert_activity(source_activity(raw_record=raw_record))

        self.assertEqual(activity.activity_id, "activity-1")
        self.assertEqual(activity.sport, "swimming")
        self.assertEqual(activity.start_time.tzinfo, ZoneInfo("Europe/Rome"))
        self.assertEqual(activity.avg_heart_rate, 120)
        self.assertIs(activity.metadata["raw_record"], raw_record)

    def test_uses_offset_when_timezone_name_is_missing(self):
        activity = convert_activity(source_activity(
            raw_record={"zone_offset": 7200},
        ))

        self.assertEqual(activity.start_time.utcoffset().total_seconds(), 7200)

    def test_falls_back_to_utc_and_key_for_missing_category(self):
        activity = convert_activity(source_activity(
            raw_record={}, category=None,
        ))

        self.assertEqual(activity.start_time.utcoffset().total_seconds(), 0)
        self.assertEqual(activity.sport, "swim")


if __name__ == "__main__":
    unittest.main()
