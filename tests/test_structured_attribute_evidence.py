import unittest

from experiments.evaluate_structured_attribute_evidence import (
    FIELDS,
    SCENARIOS,
    SEEDS,
    compare_attribute_evidence,
    evaluate_case,
    make_dataset,
    _mean_metric,
)


class StructuredAttributeEvidenceTests(unittest.TestCase):
    def test_protocol_uses_seven_scenarios_and_eight_seeds(self):
        self.assertEqual(len(SCENARIOS), 7)
        self.assertEqual(SEEDS, tuple(range(101, 109)))

    def test_same_semantic_two_geometry_modes_share_attributes(self):
        rows, labels = make_dataset(101, "same_semantic_two_geometry_modes")
        self.assertEqual(set(labels.values()), {0})
        self.assertEqual(len(rows), 48)
        self.assertNotEqual(rows[0]["geometry"], rows[-1]["geometry"])

    def test_attribute_collision_is_observationally_ambiguous(self):
        rows, labels = make_dataset(101, "different_semantic_attribute_collision")
        self.assertEqual(set(labels.values()), {0, 1})
        self.assertEqual(rows[0]["attributes"], rows[1]["attributes"])

    def test_missing_fields_return_unknown_insufficient(self):
        left = {"function": "tool", "shape": "round"}
        right = {"function": "tool", "shape": "round"}
        self.assertEqual(
            compare_attribute_evidence(left, right),
            "UNKNOWN_INSUFFICIENT",
        )

    def test_conflicting_profile_returns_unknown(self):
        left = dict(zip(FIELDS, ("tool", "round", "wood", "portable")))
        right = dict(zip(FIELDS, ("tool", "round", "metal", "fixed")))
        self.assertEqual(
            compare_attribute_evidence(left, right),
            "UNKNOWN_CONFLICT",
        )

    def test_clear_attribute_match_is_candidate_not_confirmation(self):
        left = dict(zip(FIELDS, ("tool", "round", "wood", "portable")))
        right = dict(zip(FIELDS, ("tool", "round", "wood", "portable")))
        self.assertEqual(compare_attribute_evidence(left, right), "SAME_CANDIDATE")

    def test_metric_aggregation_skips_undefined_values(self):
        cases = [
            {"attributes": {"accuracy_when_decided": None}},
            {"attributes": {"accuracy_when_decided": None}},
        ]
        self.assertIsNone(
            _mean_metric(cases, "attributes", "accuracy_when_decided")
        )
        cases.append({"attributes": {"accuracy_when_decided": 0.75}})
        self.assertEqual(
            _mean_metric(cases, "attributes", "accuracy_when_decided"),
            0.75,
        )

    def test_case_reports_pairwise_channels_separately(self):
        result = evaluate_case(101, "different_semantic_overlapping_geometry")
        self.assertEqual(result["pair_count"], 1128)
        self.assertIn("coverage", result["geometry"])
        self.assertIn("coverage", result["attributes"])


if __name__ == "__main__":
    unittest.main()
