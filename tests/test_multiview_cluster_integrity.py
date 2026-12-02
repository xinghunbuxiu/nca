import unittest

from experiments.evaluate_multiview_cluster_integrity import (
    SCENARIOS, classify_cluster, evaluate_case, make_dataset,
)


class MultiViewClusterIntegrityTests(unittest.TestCase):
    def test_five_scenarios_are_present(self):
        self.assertEqual(len(SCENARIOS), 5)
        self.assertIn("mixed_separated_secondary", SCENARIOS)
        self.assertIn("mixed_overlapping_secondary", SCENARIOS)

    def test_primary_and_secondary_views_align_by_identity(self):
        primary, secondary, labels = make_dataset(51, "mixed_separated_secondary")
        self.assertEqual({row.observation_id for row in primary}, set(labels))
        self.assertTrue(set(secondary).issubset(labels))

    def test_missing_secondary_view_is_unresolved(self):
        result = classify_cluster(("a", "b", "c"), {"a": None})
        self.assertEqual(result["status"], "UNRESOLVED_MISSING_VIEW")

    def test_small_cluster_abstains(self):
        secondary = {f"x{i}": type("Row", (), {"values": (float(i), 0.0)})()
                     for i in range(6)}
        result = classify_cluster(tuple(secondary), secondary)
        self.assertEqual(result["status"], "INSUFFICIENT_SUPPORT")

    def test_separated_secondary_groups_produce_split_signal(self):
        values = {}
        for i in range(12):
            center = -2.0 if i < 6 else 2.0
            values[str(i)] = type("Row", (), {"values": (center + i * 0.001, 0.0)})()
        result = classify_cluster(tuple(values), values)
        self.assertEqual(result["status"], "MULTIMODAL_SPLIT_SIGNAL")

    def test_overlapping_observations_do_not_assert_purity(self):
        case = evaluate_case(52, "mixed_overlapping_secondary")
        self.assertTrue(case["cluster_diagnostics"])
        self.assertTrue(all(
            item["status"] in {"NO_SPLIT_SIGNAL_NOT_PROOF", "MULTIMODAL_SPLIT_SIGNAL"}
            for item in case["cluster_diagnostics"]
        ))

    def test_evaluation_is_deterministic(self):
        self.assertEqual(
            evaluate_case(53, "mixed_separated_secondary"),
            evaluate_case(53, "mixed_separated_secondary"),
        )


if __name__ == "__main__":
    unittest.main()
