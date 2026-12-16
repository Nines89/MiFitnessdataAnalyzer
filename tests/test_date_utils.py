import unittest
from datetime import date

from mifitness_analyzer.core.date_utils import (
    parse_date,
    get_day_timestamp_range,
)


class TestDateUtils(unittest.TestCase):

    def test_parse_valid_date(self):
        result = parse_date("10/12/2026")
        self.assertEqual(result, date(2026, 12, 10))

    def test_parse_date_with_spaces(self):
        result = parse_date(" 10/12/2026 ")
        self.assertEqual(result, date(2026, 12, 10))

    def test_reject_invalid_date(self):
        with self.assertRaises(ValueError):
            parse_date("32/12/2026")

    def test_reject_wrong_format(self):
        with self.assertRaises(ValueError):
            parse_date("2026-12-10")

    def test_normal_day_duration(self):
        start, end = get_day_timestamp_range(date(2026, 12, 10))
        self.assertEqual(end - start, 86400)

    def test_summer_time_transition(self):
        # Il 29 marzo 2026 la giornata dura 23 ore.
        start, end = get_day_timestamp_range(date(2026, 3, 29))
        self.assertEqual(end - start, 23 * 3600)

    def test_winter_time_transition(self):
        # Il 25 ottobre 2026 la giornata dura 25 ore.
        start, end = get_day_timestamp_range(date(2026, 10, 25))
        self.assertEqual(end - start, 25 * 3600)


if __name__ == "__main__":
    unittest.main()