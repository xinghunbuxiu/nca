import unittest

from experiments.evaluate_conflict_aware_evidence_fusion import (
    SCENARIOS, SEEDS, make_case,
)


class ConflictAwareEvidenceFusionTests(unittest.TestCase):
    def test_protocol_matrix(self):
        self.assertEqual(len(SCENARIOS), 11)
        self.assertEqual(len(SEEDS), 8)

    def test_agreeing_channels_issue_same_candidate(self):
        result = make_case(141, "consensus_same")
        self.assertEqual(result["fusion"], "CONSENSUS_SAME_CANDIDATE")

    def test_agreeing_channels_issue_different_candidate(self):
        result = make_case(141, "consensus_different")
        self.assertEqual(result["fusion"], "CONSENSUS_DIFFERENT_CANDIDATE")

    def test_geometry_attribute_disagreement_abstains(self):
        result = make_case(141, "geometry_attribute_conflict")
        self.assertEqual(result["fusion"], "EVIDENCE_CONFLICT")

    def test_unknown_lineage_blocks_fusion(self):
        result = make_case(141, "unknown_lineage")
        self.assertEqual(result["fusion"], "UNKNOWN_PROVENANCE")

    def test_copy_reposts_do_not_inflate_declared_origins(self):
        result = make_case(141, "copied_reposts")
        for entity in ("left", "right"):
            for field in ("function", "shape", "material", "usage"):
                self.assertEqual(
                    result["profiles"][entity][field]["declared_origin_count"], 1
                )
                self.assertEqual(
                    result["profiles"][entity][field]["publisher_count"], 3
                )

    def test_spoofed_and_independent_sources_are_not_distinguishable(self):
        independent = make_case(141, "independent_roots_same_group")
        spoofed = make_case(141, "spoofed_source_ids_different_group")
        self.assertEqual(independent["fusion"], spoofed["fusion"])
        self.assertNotEqual(
            independent["actual_actor_count_for_evaluation_only"],
            spoofed["actual_actor_count_for_evaluation_only"],
        )
        self.assertNotEqual(
            independent["same_hidden_group_for_evaluation_only"],
            spoofed["same_hidden_group_for_evaluation_only"],
        )

    def test_attribute_collision_can_still_create_false_same_candidate(self):
        result = make_case(141, "attribute_collision_different_group")
        self.assertEqual(result["fusion"], "CONSENSUS_SAME_CANDIDATE")
        self.assertFalse(result["same_hidden_group_for_evaluation_only"])

    def test_deterministic(self):
        self.assertEqual(make_case(143, "copied_reposts"),
                         make_case(143, "copied_reposts"))


if __name__ == "__main__":
    unittest.main()
