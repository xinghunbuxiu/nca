import unittest
from dataclasses import replace

from nca.segmentation01_baselines import (
    empty_baseline, fixed_length_baseline, frequency_baseline,
    longest_match_baseline,
)
from nca.segmentation01_fixture_v2 import generate_segmentation01_fixture


class Segmentation01BaselinesTests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_segmentation01_fixture(20261205)

    def test_all_baselines_emit_only_valid_heldout_ids(self):
        heldout = {row.observation_id for row in self.fixture.heldout.observations}
        for predictions in (
            empty_baseline(self.fixture),
            frequency_baseline(self.fixture),
            fixed_length_baseline(self.fixture, length=2),
            longest_match_baseline(self.fixture),
        ):
            self.assertEqual(set(predictions), heldout)
            for spans in predictions.values():
                self.assertEqual(len(spans), len(set(spans)))
                self.assertTrue(all(
                    type(start) is int and type(end) is int
                    and 0 <= start < end
                    for start, end in spans
                ))

    def test_empty_baseline_has_no_predictions(self):
        result = empty_baseline(self.fixture)
        self.assertTrue(all(not spans for spans in result.values()))

    def test_fixed_length_baseline_uses_declared_window(self):
        result = fixed_length_baseline(self.fixture, length=2)
        for row in self.fixture.heldout.observations:
            self.assertEqual(
                result[row.observation_id],
                [(i, i + 2) for i in range(len(row.text) - 1)],
            )

    def test_frequency_baseline_is_deterministic(self):
        self.assertEqual(
            frequency_baseline(self.fixture),
            frequency_baseline(self.fixture),
        )

    def test_longest_match_baseline_is_deterministic(self):
        self.assertEqual(
            longest_match_baseline(self.fixture),
            longest_match_baseline(self.fixture),
        )


    def test_frequency_and_longest_match_ignore_training_order(self):
        reordered = replace(
            self.fixture,
            training=replace(
                self.fixture.training,
                observations=tuple(reversed(self.fixture.training.observations)),
            ),
        )
        self.assertEqual(
            frequency_baseline(self.fixture), frequency_baseline(reordered)
        )
        self.assertEqual(
            longest_match_baseline(self.fixture), longest_match_baseline(reordered)
        )

    def test_invalid_fixed_length_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            fixed_length_baseline(self.fixture, length=0)


if __name__ == "__main__":
    unittest.main()
