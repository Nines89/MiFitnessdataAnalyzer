import unittest
from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from mifitness_analyzer.application.swimming_analysis import SwimmingAnalysisApplication


class TestSwimmingAnalysisApplication(unittest.TestCase):
    def test_lists_then_analyzes_selected_activity(self):
        start = datetime(2026, 12, 10, 8, tzinfo=ZoneInfo("Europe/Rome"))
        timestamp = int(start.timestamp())
        source = SimpleNamespace(
            activity_id="swim-1",
            category="swimming",
            key="swim",
            start_time=timestamp,
            end_time=timestamp + 60,
            duration_seconds=60,
            distance_meters=25,
            calories=5,
            raw_record={"zone_name": "Europe/Rome"},
            raw_report={},
            title="Swim",
            sport_type=9,
            steps=0,
            sync_state="synced",
        )
        segment = (0).to_bytes(4, "little") + timestamp.to_bytes(4, "little")
        payload = timestamp.to_bytes(4, "little") + bytes([4, 3, 9, 0]) + b"\xff\xfe\x1f" + segment
        client = Mock()
        client.list_activities.return_value = [source]
        client.get_activity_detail.return_value = object()
        client.get_decrypted_sport_record.return_value = payload
        application = SwimmingAnalysisApplication(client)

        activities = application.activities_for_date(date(2026, 12, 10))
        report = application.analyze(activities[0])

        self.assertEqual(len(activities), 1)
        self.assertIn("Timestamp:", report)
        self.assertIn("Record decodificati: 0", report)
        client.get_activity_detail.assert_called_once_with(source)

    def test_rejects_unsupported_sport_before_fetching_detail(self):
        client = Mock()
        application = SwimmingAnalysisApplication(client)
        running = SimpleNamespace(
            activity_id="run-1",
            sport="running",
        )

        with self.assertRaisesRegex(ValueError, "Sport non supportato.*running"):
            application.analyze(running)

        client.get_activity_detail.assert_not_called()
        client.get_decrypted_sport_record.assert_not_called()


if __name__ == "__main__":
    unittest.main()
