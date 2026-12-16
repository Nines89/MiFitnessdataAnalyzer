import unittest

from mifitness_analyzer.sports.swimming.models import (
    SwimLength,
    SwimLap,
    HeartRateSample,
)


class TestSwimLength(unittest.TestCase):

    def test_active_length(self):
        length = SwimLength(
            start_time=100,
            end_time=140,
            distance_meters=25,
            strokes=12,
            stroke_rate=18,
            calories=5,
            stroke=2,
        )

        self.assertEqual(length.duration_seconds, 40)
        self.assertTrue(length.active)
        self.assertEqual(length.distance_meters, 25)

    def test_rest_length(self):
        rest = SwimLength(
            start_time=140,
            end_time=160,
            distance_meters=0,
            strokes=None,
            stroke_rate=None,
            calories=None,
            active=False,
        )

        self.assertEqual(rest.duration_seconds, 20)
        self.assertFalse(rest.active)
        self.assertEqual(rest.distance_meters, 0)


class TestSwimLap(unittest.TestCase):

    def setUp(self):
        self.length1 = SwimLength(
            start_time=100,
            end_time=140,
            distance_meters=25,
            strokes=12,
            stroke_rate=18,
            calories=5,
        )

        self.rest = SwimLength(
            start_time=140,
            end_time=160,
            distance_meters=0,
            strokes=None,
            stroke_rate=None,
            calories=None,
            active=False,
        )

        self.length2 = SwimLength(
            start_time=160,
            end_time=200,
            distance_meters=25,
            strokes=14,
            stroke_rate=20,
            calories=6,
        )

        self.lap = SwimLap(
            lengths=(self.length1, self.rest, self.length2)
        )

    def test_start_and_end_time(self):
        self.assertEqual(self.lap.start_time, 100)
        self.assertEqual(self.lap.end_time, 200)

    def test_duration(self):
        self.assertEqual(self.lap.duration_seconds, 100)

    def test_distance(self):
        self.assertEqual(self.lap.distance_meters, 50)

    def test_active_lengths(self):
        self.assertEqual(
            self.lap.active_lengths,
            (self.length1, self.length2),
        )

    def test_only_rest_lap(self):
        lap = SwimLap(lengths=(self.rest,))

        self.assertEqual(lap.distance_meters, 0)
        self.assertEqual(lap.active_lengths, ())
        self.assertEqual(lap.duration_seconds, 20)

class TestHeartRateSample(unittest.TestCase):

    def test_sample_creation(self):
        sample = HeartRateSample(
            timestamp=1796904015,
            bpm=86,
        )

        self.assertEqual(sample.timestamp, 1796904015)
        self.assertEqual(sample.bpm, 86)

if __name__ == "__main__":
    unittest.main()
