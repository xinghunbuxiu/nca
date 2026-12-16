import unittest

from experiments.lexical_entity_identity_boundary_105 import run_experiment


class LexicalEntityIdentityBoundary105Tests(unittest.TestCase):
    def test_perception_can_keep_two_simultaneous_individual_concepts_separate(self):
        result = run_experiment()
        self.assertTrue(result["distinct_perceptual_concepts"])
        self.assertEqual(
            [row["status"] for row in result["perception_assignments"]],
            ["CREATED", "CREATED"],
        )

    def test_same_symbol_linked_to_two_concepts_remains_ambiguous(self):
        result = run_experiment()
        self.assertEqual(result["symbol_grounding_statuses"], ["GROUNDED", "AMBIGUOUS"])
        self.assertIsNone(result["symbol_grounding_concept_id"])
        self.assertEqual(len(result["symbol_support_concept_ids"]), 2)

    def test_language_parser_collapses_both_individual_references_to_same_surface_subject(self):
        result = run_experiment()
        self.assertEqual(result["parsed_subjects"], ["杯子", "杯子"])
        self.assertTrue(result["same_surface_subject"])

    def test_fact_representation_has_no_link_to_perceptual_concept_identity(self):
        result = run_experiment()
        self.assertFalse(result["parsed_facts_have_entity_reference"])

    def test_functional_relation_query_reports_conflict_without_entity_disambiguation(self):
        result = run_experiment()
        self.assertEqual(result["fact_memory_count"], 2)
        self.assertEqual(result["fact_subjects"], ["杯子"])
        self.assertEqual(result["functional_query"], "CONFLICT")


if __name__ == "__main__":
    unittest.main()
