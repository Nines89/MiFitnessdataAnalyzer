
import unittest

from mifitness_analyzer.sports.swimming.models import SwimLength
from mifitness_analyzer.analysis.swimming_analysis import (
    SwimInterval,
    calculate_intervals,
)


class TestCalculateIntervals(unittest.TestCase):

    def setUp(self):
        self.length_1 = SwimLength(
            start_time=0,
            end_time=30,
            distance_meters=25,
            strokes=12,
            stroke_rate=24,
            calories=6,
        )

        self.length_2 = SwimLength(
            start_time=35,
            end_time=65,
            distance_meters=25,
            strokes=13,
            stroke_rate=26,
            calories=7,
        )

        self.length_3 = SwimLength(
            start_time=70,
            end_time=100,
            distance_meters=25,
            strokes=14,
            stroke_rate=28,
            calories=8,
        )

    def test_calculates_intervals(self):
        intervals = calculate_intervals([
            self.length_1,
            self.length_2,
            self.length_3,
        ])

        self.assertEqual(len(intervals), 2)

        self.assertEqual(intervals[0].start_time, 30)
        self.assertEqual(intervals[0].end_time, 35)
        self.assertEqual(intervals[0].duration_seconds, 5)

        self.assertEqual(intervals[1].start_time, 65)
        self.assertEqual(intervals[1].end_time, 70)
        self.assertEqual(intervals[1].duration_seconds, 5)

    def test_sorts_lengths_chronologically(self):
        intervals = calculate_intervals([
            self.length_3,
            self.length_1,
            self.length_2,
        ])

        self.assertEqual(
            intervals[0].previous_length,
            self.length_1,
        )
        self.assertEqual(
            intervals[1].next_length,
            self.length_3,
        )

    def test_preserves_zero_duration_intervals(self):
        adjacent_length = SwimLength(
            start_time=30,
            end_time=60,
            distance_meters=25,
            strokes=12,
            stroke_rate=24,
            calories=6,
        )

        intervals = calculate_intervals([
            self.length_1,
            adjacent_length,
        ])

        self.assertEqual(len(intervals), 1)
        self.assertEqual(intervals[0].duration_seconds, 0)
        self.assertFalse(intervals[0].overlaps)

    def test_identifies_overlapping_lengths(self):
        overlapping_length = SwimLength(
            start_time=25,
            end_time=55,
            distance_meters=25,
            strokes=12,
            stroke_rate=24,
            calories=6,
        )

        intervals = calculate_intervals([
            self.length_1,
            overlapping_length,
        ])

        self.assertEqual(intervals[0].duration_seconds, -5)
        self.assertTrue(intervals[0].overlaps)

    def test_empty_and_single_length(self):
        self.assertEqual(calculate_intervals([]), [])

        self.assertEqual(
            calculate_intervals([self.length_1]),
            [],
        )


if __name__ == "__main__":
    unittest.main()
