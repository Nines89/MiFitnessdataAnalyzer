import unittest

from mifitness_analyzer.parsers.swimming_decoder import (
    SwimmingRecord,
    SwimmingSegment,
    decode_swimming_marker,
    parse_swimming_records,
    reconstruct_heart_rate,
    reconstruct_swim_lengths,
)


class TestReconstructHeartRate(unittest.TestCase):

    def test_preserves_timestamps_and_gaps(self):
        records = [
            SwimmingRecord(
                timestamp=137,
                flag=0,
                heart_rate_data=bytes([0, 0, 80, 81]),
            ),
            SwimmingRecord(
                timestamp=137,
                flag=1,
            ),
            SwimmingRecord(
                timestamp=145,
                flag=0,
                heart_rate_data=bytes([82, 0, 83]),
            ),
        ]

        samples = reconstruct_heart_rate(records, start_timestamp=100)

        self.assertEqual(
            [(s.timestamp, s.bpm) for s in samples],
            [
                (103, 80),
                (104, 81),
                (142, 82),
                (144, 83),
            ],
        )


class TestReconstructSwimLengths(unittest.TestCase):

    def test_reconstructs_lengths_and_ignores_markers(self):
        records = [
            SwimmingRecord(
                timestamp=137,
                flag=0,
                style=2,
                pace=120,
                distance_meters=25,
                calories=6,
                strokes=12,
                stroke_rate=24,
            ),
            SwimmingRecord(
                timestamp=145,
                flag=1,
            ),
        ]

        lengths = reconstruct_swim_lengths(records)

        self.assertEqual(len(lengths), 1)

        length = lengths[0]

        self.assertEqual(length.start_time, 107.0)
        self.assertEqual(length.end_time, 137.0)
        self.assertEqual(length.duration_seconds, 30.0)
        self.assertEqual(length.distance_meters, 25.0)
        self.assertEqual(length.strokes, 12)
        self.assertEqual(length.stroke_rate, 24)
        self.assertEqual(length.calories, 6)
        self.assertEqual(length.stroke, 2)
        self.assertTrue(length.active)


class TestDecodeSwimmingMarker(unittest.TestCase):

    def test_decodes_marker_fields(self):
        record = SwimmingRecord(
            timestamp=1796904113,
            flag=1,
            raw_data=bytes.fromhex(
                "01 b5 9a 1a 6b 04 98 00 d0 00"
            ),
        )

        marker = decode_swimming_marker(record)

        self.assertEqual(marker.timestamp, 1796904113)
        self.assertEqual(marker.code, 4)
        self.assertEqual(marker.value_a, 152)
        self.assertEqual(marker.value_b, 208)
        self.assertEqual(
            marker.raw_data,
            bytes.fromhex("01 b5 9a 1a 6b 04 98 00 d0 00"),
        )

    def test_rejects_non_marker_record(self):
        record = SwimmingRecord(
            timestamp=1796904113,
            flag=0,
        )

        with self.assertRaises(ValueError):
            decode_swimming_marker(record)

    def test_rejects_invalid_marker_size(self):
        record = SwimmingRecord(
            timestamp=1796904113,
            flag=1,
            raw_data=bytes.fromhex("01 b5 9a 1a 6b 04 98 00"),
        )

        with self.assertRaises(ValueError):
            decode_swimming_marker(record)


class TestParseSwimmingRecords(unittest.TestCase):

    def test_preserves_distinct_marker_raw_data(self):
        marker_1 = (
            b"\x01"
            + (1000).to_bytes(4, "little")
            + bytes([4, 10, 0, 20, 0])
        )

        marker_2 = (
            b"\x01"
            + (1005).to_bytes(4, "little")
            + bytes([5, 11, 0, 21, 0])
        )

        segment = SwimmingSegment(
            record_count=2,
            start_timestamp=1000,
            records_data=marker_1 + marker_2,
        )

        with self.assertLogs(
            "mifitness_analyzer.parsers.swimming_decoder",
            level="DEBUG",
        ) as captured:
            records = parse_swimming_records(
                segment,
                duration_seconds=20,
            )

        self.assertEqual(len(records), 2)
        self.assertIn("Candidati record FDS", " ".join(captured.output))
        self.assertEqual(records[0].raw_data, marker_1)
        self.assertEqual(records[1].raw_data, marker_2)
        self.assertNotEqual(
            records[0].raw_data,
            records[1].raw_data,
        )

if __name__ == "__main__":
    unittest.main()
