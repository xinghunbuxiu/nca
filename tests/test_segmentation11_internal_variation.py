import unittest
from pathlib import Path

from experiments.run_segmentation11_composition_transfer import load_fixture
from experiments.segmentation11_sequence_dependence import run_sequence_dependence_diagnostic


class Segmentation11InternalVariationTests(unittest.TestCase):
    def test_context_change_transfers_but_internal_edits_break_exact_surface(self):
        training, targets, manifest = load_fixture(
            Path("data/seg11_internal_variation_fixture_v1.jsonl")
        )
        result = run_sequence_dependence_diagnostic(
            training, targets, seeds=tuple(range(32)),
            min_length=2, max_length=3,
            min_occurrences=4, min_distinct_observations=4,
            min_left_context_diversity=2, min_right_context_diversity=2,
            max_candidates=64,
        )
        observed = result["observed"]
        inventory = {row["surface"] for row in observed["candidate_inventory"]}
        self.assertEqual(inventory, {"云舟", "青石桥"})
        self.assertTrue(observed["target_outputs"]["rv-te-context"])
        self.assertTrue(observed["target_outputs"]["rv-te-context-long"])
        self.assertEqual(observed["target_outputs"]["rv-te-insert"], [])
        self.assertEqual(observed["target_outputs"]["rv-te-substitute"], [])
        self.assertEqual(observed["target_outputs"]["rv-te-delete"], [])
        self.assertEqual(manifest["source_family_overlap_count"], 0)
        self.assertFalse(result["gold_labels_used"])


if __name__ == "__main__":
    unittest.main()
