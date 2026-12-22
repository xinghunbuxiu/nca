import unittest

from experiments.run_segmentation11_candidate_relationship_network import fixture
from experiments.segmentation11_relationship_stability import run_relationship_stability_audit


class RelationshipStabilityTests(unittest.TestCase):
    def test_input_order_does_not_change_edge_set(self):
        result = run_relationship_stability_audit(fixture())
        self.assertTrue(result["scenarios"]["input_order_permutation"]["edge_set_invariant"])

    def test_context_change_preserves_edges_but_context_is_auditable(self):
        result = run_relationship_stability_audit(fixture())
        scenario = result["scenarios"]["context_only_change"]
        self.assertTrue(scenario["edge_set_invariant"])
        self.assertEqual(scenario["added_edges"], 0)
        self.assertEqual(scenario["removed_edges"], 0)

    def test_duplicate_record_does_not_create_a_new_event(self):
        result = run_relationship_stability_audit(fixture())
        scenario = result["scenarios"]["duplicate_record_same_event"]
        self.assertEqual(scenario["unique_event_count_before"], scenario["unique_event_count_after"])
        self.assertEqual(scenario["occurrence_count_after"], scenario["occurrence_count_before"] + 1)
        self.assertGreater(scenario["added_edges"], 0)

    def test_candidate_inventory_change_adds_competition_without_selection(self):
        result = run_relationship_stability_audit(fixture())
        scenario = result["scenarios"]["candidate_inventory_addition"]
        self.assertGreater(scenario["added_edges"], 0)
        self.assertFalse(scenario["edge_set_invariant"])
        self.assertEqual(result["interpretation"]["selection"], "NONE_NO_WINNER_NO_SEGMENTATION_PATH")

    def test_baseline_does_not_mutate_input(self):
        rows = fixture()
        before = [dict(row) for row in rows]
        run_relationship_stability_audit(rows)
        self.assertEqual(rows, before)


if __name__ == "__main__":
    unittest.main()
