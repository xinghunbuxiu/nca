import unittest

from experiments.evaluate_fusion_state_machine_validation import (
    ATTRIBUTE_STATUSES, GEOMETRY_STATUSES, LINEAGE_STATUSES,
    evaluate, specification,
)
from experiments.evaluate_conflict_aware_evidence_fusion import fuse_evidence


class FusionStateMachineValidationTests(unittest.TestCase):
    def test_exhaustive_status_matrix(self):
        result = evaluate()
        self.assertTrue(result["passed"])
        self.assertEqual(result["summary"]["combination_count"], 48)
        self.assertEqual(result["summary"]["specification_mismatches"], 0)

    def test_candidate_requires_complete_lineage(self):
        for geometry in GEOMETRY_STATUSES:
            for attribute in ATTRIBUTE_STATUSES:
                for lineage in LINEAGE_STATUSES[1:]:
                    self.assertFalse(
                        fuse_evidence(geometry, attribute, lineage).startswith("CONSENSUS_")
                    )

    def test_candidate_requires_channel_agreement(self):
        for geometry in ("SAME_CANDIDATE", "DIFFERENT_CANDIDATE"):
            opposite = "DIFFERENT_CANDIDATE" if geometry == "SAME_CANDIDATE" else "SAME_CANDIDATE"
            self.assertEqual(
                fuse_evidence(geometry, opposite, "COMPLETE_DECLARED_LINEAGE"),
                "EVIDENCE_CONFLICT",
            )

    def test_unknown_geometry_never_creates_candidate(self):
        for attribute in ATTRIBUTE_STATUSES:
            self.assertFalse(
                fuse_evidence("UNKNOWN_GEOMETRY", attribute,
                              "COMPLETE_DECLARED_LINEAGE").startswith("CONSENSUS_")
            )

    def test_unknown_lineage_has_priority_over_channel_consensus(self):
        for lineage in LINEAGE_STATUSES[1:]:
            self.assertEqual(
                fuse_evidence("SAME_CANDIDATE", "SAME_CANDIDATE", lineage),
                lineage,
            )

    def test_conflict_and_insufficient_attribute_states_are_not_votes(self):
        self.assertEqual(
            fuse_evidence("SAME_CANDIDATE", "UNKNOWN_CONFLICT",
                          "COMPLETE_DECLARED_LINEAGE"),
            "UNKNOWN_CONFLICT",
        )
        self.assertEqual(
            fuse_evidence("SAME_CANDIDATE", "UNKNOWN_INSUFFICIENT",
                          "COMPLETE_DECLARED_LINEAGE"),
            "UNKNOWN_INSUFFICIENT",
        )

    def test_specification_covers_all_combinations(self):
        self.assertEqual(len(GEOMETRY_STATUSES) * len(ATTRIBUTE_STATUSES)
                         * len(LINEAGE_STATUSES), 48)
        for geometry in GEOMETRY_STATUSES:
            for attribute in ATTRIBUTE_STATUSES:
                for lineage in LINEAGE_STATUSES:
                    self.assertEqual(
                        fuse_evidence(geometry, attribute, lineage),
                        specification(geometry, attribute, lineage),
                    )

    def test_seeded_fuzz_invariants(self):
        result = evaluate()
        self.assertEqual(result["summary"]["fuzz_case_count"], 1000)
        self.assertTrue(result["assertions"][
            "1000_seeded_fuzz_cases_preserve_candidate_invariants"
        ])


if __name__ == "__main__":
    unittest.main()
