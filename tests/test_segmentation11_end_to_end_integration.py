import unittest
from experiments.run_segmentation11_end_to_end_integration import run_integration


class EndToEndIntegrationTests(unittest.TestCase):
    def test_all_layers_preserve_occurrences_and_provenance(self):
        result = run_integration()
        self.assertTrue(all(result["integration"].values()))
        self.assertEqual(result["layers"]["joint_span_lineage_evidence"]["totals"]["occurrence_count"], 3)

    def test_merge_parent_acceptance_is_not_inherited(self):
        result = run_integration()
        lifecycle = result["layers"]["support_link_lifecycle"]
        child = next(x for x in lifecycle["links"] if x["link_id"] == "merged-child")
        self.assertEqual(child["lifecycle_state"], "PROPOSED")
        self.assertEqual(child["revision"], 0)
        self.assertEqual(result["layers"]["lineage_scoped_support"]["derived_link_parent_map"]["merged-child"],
                         ["owner:o1", "parent-b"])

    def test_candidate_transition_does_not_inflate_root_evidence(self):
        result = run_integration()
        joint = result["layers"]["joint_span_lineage_evidence"]
        self.assertEqual(joint["totals"]["independent_root_event_count"], 2)
        self.assertEqual(joint["totals"]["occurrence_count"], 3)


if __name__ == "__main__":
    unittest.main()
