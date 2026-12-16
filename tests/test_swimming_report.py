import unittest

from mifitness_analyzer.parsers.fds_header import FDSHeader
from mifitness_analyzer.parsers.swimming_decoder import SwimmingSegment
from mifitness_analyzer.reports.swimming_report import render_swimming_report


class TestSwimmingReport(unittest.TestCase):
    def test_renders_decoded_activity_summary(self):
        header = FDSHeader(
            timestamp=1000,
            timezone_offset_minutes=60,
            version=3,
            sport_type=9,
            reserved_byte=0,
            data_valid=b"\xff\xfe\x1f",
            body_data=b"",
        )
        segment = SwimmingSegment(
            record_count=0,
            start_timestamp=1000,
            records_data=b"",
        )

        report = render_swimming_report(header, segment, ())

        self.assertIn("Record decodificati: 0", report)
        self.assertIn("Nessun campione HR disponibile.", report)
        self.assertIn("STATISTICHE AGGREGATE VASCHE", report)


if __name__ == "__main__":
    unittest.main()
