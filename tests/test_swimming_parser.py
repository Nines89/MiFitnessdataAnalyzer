import unittest
from types import SimpleNamespace

from mifitness_analyzer.parsers.swimming_parser import (
    SwimmingParser,
    fit_swim_stroke,
)


def make_sample(end_time, distance, pace=160, extras=None):
    return SimpleNamespace(
        raw_sample={
            "pace": pace,
            "extras": {
                "1": end_time,
                **(extras or {}),
            },
        },
        distance_meters=distance,
        calories=5,
    )


def make_detail(samples, start=100, duration=80):
    return SimpleNamespace(
        start_time=start,
        total_duration_seconds=duration,
        samples=samples,
    )


class TestSwimmingParser(unittest.TestCase):

    def setUp(self):
        self.parser = SwimmingParser()

    def test_reconstructs_two_lengths(self):
        detail = make_detail([
            make_sample(140, 25, extras={"16": 12, "17": 18, "11": 2}),
            make_sample(180, 25, extras={"16": 14, "17": 20, "11": 2}),
        ])

        laps = self.parser.parse(detail)

        self.assertEqual(len(laps), 1)
        self.assertEqual(len(laps[0].active_lengths), 2)
        self.assertEqual(laps[0].distance_meters, 50)
        self.assertEqual(laps[0].start_time, 100)
        self.assertEqual(laps[0].end_time, 180)

    def test_marker_separates_active_sets(self):
        detail = make_detail([
            make_sample(140, 25),
            make_sample(180, 25),
            make_sample(200, 0),
            make_sample(240, 25),
        ], duration=140)

        laps = self.parser.parse(detail)

        self.assertEqual(len(laps), 3)
        self.assertEqual(laps[0].distance_meters, 50)
        self.assertEqual(laps[1].distance_meters, 0)
        self.assertFalse(laps[1].active_lengths)
        self.assertEqual(laps[2].distance_meters, 25)

    def test_adds_final_rest(self):
        detail = make_detail([
            make_sample(140, 25),
        ], duration=60)

        laps = self.parser.parse(detail)

        self.assertEqual(len(laps), 2)
        self.assertEqual(laps[1].distance_meters, 0)
        self.assertEqual(laps[1].start_time, 140)
        self.assertEqual(laps[1].end_time, 160)

    def test_stroke_conversion(self):
        self.assertEqual(fit_swim_stroke(2), 2)
        self.assertIsNone(fit_swim_stroke(99))
        self.assertIsNone(fit_swim_stroke(None))


if __name__ == "__main__":
    unittest.main()

