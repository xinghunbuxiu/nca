import unittest

from experiments.segmentation11_branch_merge_evidence_factorial import run_event_lineage_factorial


class BranchMergeEvidenceFactorialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = run_event_lineage_factorial()

    def test_topology_is_identical_across_all_lineage_variants(self):
        signatures = {
            (item["edge_count"], item["final_path_count"])
            for item in self.results.values()
        }
        self.assertEqual(signatures, {(13, 8)})

    def test_independent_branch_adds_one_root_without_changing_paths(self):
        result = self.results["independent_branch"]
        self.assertEqual(result["independent_root_event_count"], 2)
        self.assertEqual(result["final_root_event_ids"], ["event-A0", "event-B3-independent"])
        self.assertEqual(result["final_path_count"], 8)

    def test_derived_branch_does_not_add_an_independent_root(self):
        result = self.results["derived_branch"]
        self.assertEqual(result["independent_root_event_count"], 1)
        self.assertEqual(result["final_root_event_ids"], ["event-A0"])
        self.assertEqual(result["final_path_count"], 8)

    def test_unresolved_branch_does_not_become_a_false_root(self):
        result = self.results["unresolved_branch"]
        self.assertEqual(result["independent_root_event_count"], 1)
        self.assertEqual(result["final_root_event_ids"], ["event-A0"])
        self.assertGreater(result["unresolved_event_count"], 0)
        self.assertTrue(result["final_unresolved_event_ids"])
        self.assertEqual(result["final_path_count"], 8)

    def test_baseline_is_one_root_and_no_unresolved_events(self):
        result = self.results["baseline"]
        self.assertEqual(result["independent_root_event_count"], 1)
        self.assertEqual(result["final_root_event_ids"], ["event-A0"])
        self.assertEqual(result["unresolved_event_count"], 0)
        self.assertEqual(result["final_path_count"], 8)

    def test_structural_invariants_hold_for_every_variant(self):
        for item in self.results.values():
            self.assertTrue(all(item["audit"]["invariants"].values()))


if __name__ == "__main__":
    unittest.main()
