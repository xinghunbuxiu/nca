import unittest

from experiments.evaluate_multiview_evidence import (
    POLICIES, SCENARIOS, _classify_secondary_evidence, evaluate_case, make_multiview_dataset,
)


class MultiViewEvidenceTests(unittest.TestCase):
    def test_protocol_contains_ambiguity_and_nonidentifiability_controls(self):
        self.assertEqual(len(SCENARIOS), 4)
        self.assertIn("identical_observables_distinct_truth", SCENARIOS)
        self.assertEqual(len(POLICIES), 5)

    def test_views_are_separate_and_ids_are_aligned(self):
        primary, secondary, labels = make_multiview_dataset(
            31, "primary_overlap_secondary_separated"
        )
        self.assertEqual([r.observation_id for r in primary],
                         [r.observation_id for r in secondary])
        self.assertEqual(len(labels), len(primary))
        self.assertEqual(len(primary[0].values), 2)

    def test_candidate_evidence_is_tristate_not_identity_confirmation(self):
        result = evaluate_case(31, "primary_overlap_secondary_separated")
        for candidate in result["candidate_diagnostics"]:
            self.assertIn(candidate["evidence_status"], {
                "CONTRADICTED_BY_SECOND_VIEW",
                "NON_IDENTIFIABLE_OVERLAP",
                "NO_CONTRADICTION_BUT_NOT_PROOF",
                "UNRESOLVED_MISSING_VIEW",
            })

    def test_secondary_view_can_contradict_an_explicit_candidate_pair(self):
        # Controlled classifier test only: this pair is supplied as a test
        # fixture, not claimed to have been discovered by ConceptLearner.
        self.assertEqual(
            _classify_secondary_evidence({"gap_ratio": 8.0, "bridge_ratio": 0.0}),
            "CONTRADICTED_BY_SECOND_VIEW",
        )

    def test_missing_view_is_unresolved(self):
        self.assertEqual(
            _classify_secondary_evidence({"gap_ratio": None, "bridge_ratio": None}),
            "UNRESOLVED_MISSING_VIEW",
        )

    def test_evaluation_is_deterministic(self):
        self.assertEqual(
            evaluate_case(32, "overlap_both_views"),
            evaluate_case(32, "overlap_both_views"),
        )


if __name__ == "__main__":
    unittest.main()
