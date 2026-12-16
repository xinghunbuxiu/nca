import unittest

from experiments.temporal_proposition_boundary_104 import run_experiment


class TemporalPropositionBoundary104Tests(unittest.TestCase):
    def test_explicit_model_time_advances_but_is_not_attached_to_input_validity(self):
        result = run_experiment()
        self.assertEqual(result["ticks"], [0, 5])
        self.assertEqual(len(result["time_advance_event_ids"]), 1)
        self.assertFalse(result["input_payloads_have_explicit_valid_time"])

    def test_successive_locations_are_retained_as_distinct_candidates(self):
        result = run_experiment()
        self.assertEqual(
            result["candidate_facts"],
            [
                ("杯子", "位于", "厨房", True),
                ("杯子", "位于", "办公室", True),
            ],
        )
        self.assertTrue(result["both_candidates_retained"])

    def test_legacy_functional_relation_query_collapses_temporal_succession_into_conflict(self):
        result = run_experiment()
        self.assertEqual(result["legacy_functional_relation_query_status"], "CONFLICT")

    def test_evidence_assessment_is_per_exact_object_claim_not_temporal_resolution(self):
        result = run_experiment()
        self.assertEqual(result["first_claim_assessment"], "INSUFFICIENT")
        self.assertEqual(result["second_claim_assessment"], "INSUFFICIENT")

    def test_event_chain_integrity_remains_valid(self):
        result = run_experiment()
        self.assertTrue(result["integrity"]["valid"])
        self.assertEqual(result["integrity"]["input_count"], 2)
        self.assertEqual(result["integrity"]["knowledge_candidate_count"], 2)


if __name__ == "__main__":
    unittest.main()
