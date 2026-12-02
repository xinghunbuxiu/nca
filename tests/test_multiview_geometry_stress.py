import unittest

from experiments.evaluate_multiview_geometry_stress import (
    FROZEN_SPLIT_THRESHOLD, SCENARIOS, SEEDS, make_dataset,
)


class MultiViewGeometryStressTests(unittest.TestCase):
    def test_scenario_and_seed_matrix_is_frozen(self):
        self.assertEqual(len(SCENARIOS), 8)
        self.assertEqual(len(SEEDS), 8)
        self.assertEqual(FROZEN_SPLIT_THRESHOLD, 0.55)

    def test_all_scenarios_have_id_aligned_secondary_observations(self):
        for scenario in SCENARIOS:
            rows, secondary, labels = make_dataset(65, scenario)
            self.assertEqual(len(rows), 48)
            self.assertEqual(set(row.observation_id for row in rows), set(secondary))
            self.assertEqual(set(secondary), set(labels))

    def test_primary_view_does_not_encode_hidden_group(self):
        for scenario in SCENARIOS:
            rows, _, labels = make_dataset(67, scenario)
            groups = {}
            for row in rows:
                groups.setdefault(labels[row.observation_id], []).append(row.values)
            if len(groups) == 2:
                means = []
                for vectors in groups.values():
                    means.append(tuple(sum(v[d] for v in vectors) / len(vectors)
                                        for d in range(2)))
                self.assertLess(sum((a-b)**2 for a, b in zip(*means)) ** 0.5, 0.04)

    def test_density_bimodal_control_is_one_evaluator_class(self):
        rows, _, labels = make_dataset(68, "pure_density_bimodal")
        self.assertEqual(set(labels.values()), {0})
        self.assertEqual(len(rows), 48)


if __name__ == "__main__":
    unittest.main()
