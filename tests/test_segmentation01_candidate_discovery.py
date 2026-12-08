import unittest
from dataclasses import replace

from nca.segmentation01_candidate_discovery import discover_expression_candidates
from nca.segmentation01_fixture_v2 import generate_segmentation01_fixture


class Segmentation01CandidateDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_segmentation01_fixture(20261205)

    def run_learner(self, **kwargs):
        return discover_expression_candidates(
            self.fixture.training, self.fixture.heldout, **kwargs
        )

    def test_candidates_have_multiple_raw_observation_evidence(self):
        result = self.run_learner()
        self.assertTrue(result.candidates)
        training_ids = {
            row.observation_id for row in self.fixture.training.observations
        }
        for candidate in result.candidates:
            self.assertGreaterEqual(candidate.occurrence_count, 3)
            self.assertGreaterEqual(candidate.distinct_observation_count, 2)
            self.assertGreaterEqual(candidate.left_context_diversity, 2)
            self.assertGreaterEqual(candidate.right_context_diversity, 2)
            self.assertTrue(set(candidate.evidence_observation_ids) <= training_ids)

    def test_predictions_cover_only_heldout_ids_and_valid_spans(self):
        result = self.run_learner()
        heldout = {row.observation_id: row.text for row in self.fixture.heldout.observations}
        self.assertEqual(set(result.predictions), set(heldout))
        for oid, spans in result.predictions.items():
            self.assertEqual(len(spans), len(set(spans)))
            self.assertTrue(all(0 <= start < end <= len(heldout[oid]) for start, end in spans))

    def test_deterministic_for_same_public_input(self):
        self.assertEqual(self.run_learner(), self.run_learner())

    def test_training_order_does_not_change_candidates_or_predictions(self):
        reordered = replace(
            self.fixture.training,
            observations=tuple(reversed(self.fixture.training.observations)),
        )
        result = discover_expression_candidates(reordered, self.fixture.heldout)
        self.assertEqual(result, self.run_learner())

    def test_strict_evidence_threshold_returns_unknown(self):
        result = self.run_learner(min_occurrences=10_000)
        self.assertEqual(result.candidates, ())
        self.assertTrue(all(not spans for spans in result.predictions.values()))
        self.assertEqual(
            set(result.unknown_reasons), set(result.predictions)
        )


    def test_candidate_limit_is_respected(self):
        result = self.run_learner(max_candidates=3)
        self.assertEqual(len(result.candidates), 3)

    def test_invalid_configuration_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "max_length"):
            self.run_learner(min_length=4, max_length=2)
        with self.assertRaisesRegex(ValueError, "max_candidates"):
            self.run_learner(max_candidates=0)


if __name__ == "__main__":
    unittest.main()
