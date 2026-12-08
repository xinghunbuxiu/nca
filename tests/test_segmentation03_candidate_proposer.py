import unittest

from nca.segmentation03_candidate_proposer import propose_candidates
from nca.segmentation03_proposal import validate_candidate_proposal


class Segmentation03CandidateProposerTests(unittest.TestCase):
    def test_discovers_recurrent_substring_without_dictionary(self):
        observations = {
            "a": "我看山海风来到海边",
            "b": "听说山海风吹过山谷",
            "c": "远处山海风记录远方",
        }
        proposal = propose_candidates(observations)
        surfaces = {row["surface"] for row in proposal["candidates"]}
        self.assertIn("山海风", surfaces)
        validated = validate_candidate_proposal(observations, proposal)
        self.assertGreater(validated["occurrence_count"], 0)

    def test_preserves_overlapping_candidate_hypotheses(self):
        observations = {
            "a": "山海风铃",
            "b": "山海风景",
            "c": "山海风吹",
            "d": "山海风来",
        }
        proposal = propose_candidates(
            observations, min_occurrences=3, min_distinct_observations=2,
            min_left_context_diversity=1, min_right_context_diversity=1,
        )
        surfaces = {row["surface"] for row in proposal["candidates"]}
        self.assertIn("山海风", surfaces)
        self.assertIn("山海", surfaces)

    def test_deterministic_for_same_input(self):
        observations = {"b": "海风吹过", "a": "海风来到"}
        first = propose_candidates(observations)
        second = propose_candidates(dict(reversed(list(observations.items()))))
        self.assertEqual(first, second)

    def test_can_abstain_when_no_recurrence(self):
        observations = {"a": "甲乙丙", "b": "丁戊己"}
        proposal = propose_candidates(observations)
        self.assertEqual(proposal["candidates"], [])
        self.assertEqual(proposal["evidence"], [])

    def test_does_not_emit_duplicate_occurrence_records(self):
        observations = {"a": "山海风山海风", "b": "山海风山海风"}
        proposal = propose_candidates(
            observations, min_occurrences=2, min_distinct_observations=2,
            min_left_context_diversity=1, min_right_context_diversity=1,
        )
        validated = validate_candidate_proposal(observations, proposal)
        self.assertEqual(validated["occurrence_count"],
                         sum(len(c["occurrences"]) for c in proposal["candidates"]))


if __name__ == "__main__":
    unittest.main()
