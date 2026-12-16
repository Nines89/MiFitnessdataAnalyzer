
import unittest

from mifitness_analyzer.sports.swimming.models import SwimLength
from mifitness_analyzer.analysis.swimming_analysis import (
    SwimGroup,
    group_swim_lengths,
)


class TestGroupSwimLengths(unittest.TestCase):

    def setUp(self):
        self.lengths = [
            SwimLength(0, 30, 25, 12, 24, 6),
            SwimLength(35, 65, 25, 13, 26, 7),
            SwimLength(70, 130, 50, 20, 28, 12),
            SwimLength(135, 165, 25, 12, 24, 6),
        ]

    def test_groups_by_distance(self):
        groups = group_swim_lengths(
            self.lengths,
            group_distance_meters=50,
        )

        self.assertEqual(len(groups), 3)
        self.assertEqual(
            [group.distance_meters for group in groups],
            [50, 50, 25],
        )
        self.assertEqual(
            [group.is_complete for group in groups],
            [True, True, False],
        )

    def test_groups_by_length_count(self):
        groups = group_swim_lengths(
            self.lengths,
            group_length_count=2,
        )

        self.assertEqual(len(groups), 2)
        self.assertEqual(
            [group.length_count for group in groups],
            [2, 2],
        )
        self.assertEqual(
            [group.distance_meters for group in groups],
            [50, 75],
        )

    def test_sorts_lengths_chronologically(self):
        groups = group_swim_lengths(
            [
                self.lengths[2],
                self.lengths[0],
                self.lengths[1],
            ],
            group_length_count=2,
        )

        self.assertEqual(
            groups[0].lengths,
            (self.lengths[0], self.lengths[1]),
        )

    def test_preserves_incomplete_final_group(self):
        groups = group_swim_lengths(
            self.lengths,
            group_distance_meters=100,
        )

        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[-1].distance_meters, 25)
        self.assertFalse(groups[-1].is_complete)

    def test_rejects_missing_grouping_criterion(self):
        with self.assertRaises(ValueError):
            group_swim_lengths(self.lengths)

    def test_rejects_both_grouping_criteria(self):
        with self.assertRaises(ValueError):
            group_swim_lengths(
                self.lengths,
                group_distance_meters=50,
                group_length_count=2,
            )

    def test_rejects_invalid_distance(self):
        with self.assertRaises(ValueError):
            group_swim_lengths(
                self.lengths,
                group_distance_meters=0,
            )

    def test_rejects_invalid_length_count(self):
        with self.assertRaises(ValueError):
            group_swim_lengths(
                self.lengths,
                group_length_count=0,
            )

    def test_empty_input(self):
        groups = group_swim_lengths(
            [],
            group_distance_meters=100,
        )

        self.assertEqual(groups, [])


if __name__ == "__main__":
    unittest.main()
