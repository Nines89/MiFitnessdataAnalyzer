import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock
from zoneinfo import ZoneInfo

from mifitness_analyzer.application.swimming_workflow import SwimmingActivityWorkflow
from mifitness_analyzer.core.models import Activity


class TestSwimmingActivityWorkflow(unittest.TestCase):
    def test_acquires_decodes_and_preserves_original_payload(self):
        timestamp = 1_796_903_996
        segment = (0).to_bytes(4, "little") + timestamp.to_bytes(4, "little")
        payload = (
            timestamp.to_bytes(4, "little")
            + bytes([4, 3, 9, 0])
            + b"\xff\xfe\x1f"
            + segment
        )
        client = Mock()
        source_activity = object()
        detail = object()
        client.get_activity_detail.return_value = detail
        client.get_decrypted_sport_record.return_value = payload
        activity = Activity(
            activity_id="swim-1",
            sport="swimming",
            start_time=datetime.fromtimestamp(timestamp, ZoneInfo("Europe/Rome")),
            end_time=datetime.fromtimestamp(timestamp + 60, ZoneInfo("Europe/Rome")),
            duration_seconds=60,
        )

        result = SwimmingActivityWorkflow(client).decode(activity, source_activity)

        self.assertEqual(result.raw_payload, payload)
        self.assertEqual(result.header.timestamp, timestamp)
        self.assertEqual(result.segment.record_count, 0)
        self.assertEqual(result.records, ())
        client.get_activity_detail.assert_called_once_with(source_activity)
        client.get_decrypted_sport_record.assert_called_once_with(source_activity, detail)


if __name__ == "__main__":
    unittest.main()
