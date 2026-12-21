import unittest

from experiments.run_segmentation11_synthetic_structural_stress import (
    CONFIG,
    TARGETS,
    TRAINING,
    run_synthetic_stress_diagnostic,
)


class Segmentation11SyntheticStructuralStressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run_synthetic_stress_diagnostic()

    def test_fixture_is_frozen_and_shared_by_both_methods(self):
        diagnostic = self.result["diagnostic"]
        self.assertTrue(diagnostic["comparison"]["same_exact_input_manifest"])
        self.assertEqual(
            {row["input_manifest_sha256"] for row in diagnostic["methods"]},
            {diagnostic["input_manifest_sha256"]},
        )
        self.assertTrue(set(TRAINING).isdisjoint(TARGETS))
        self.assertEqual(self.result["config"], CONFIG)
        self.assertEqual(self.result["fixture"]["training_count"], len(TRAINING))
        self.assertEqual(self.result["fixture"]["target_count"], len(TARGETS))

    def test_b_preserves_nested_and_crossing_hypotheses(self):
        summary = self.result["structural_summary"]
        self.assertGreater(summary["method_b_nested_pair_count"], 0)
        self.assertGreater(summary["method_b_crossing_pair_count"], 0)
        self.assertGreater(summary["method_b_multicodepoint_span_count"], 0)
        self.assertEqual(summary["method_a_overlapping_pair_count"], 0)

    def test_punctuation_is_excluded_and_no_proposal_is_retained(self):
        summary = self.result["structural_summary"]
        self.assertTrue(summary["punctuation_and_whitespace_excluded"])
        self.assertIn("stress-te-03", summary["both_no_proposal_target_ids"])
        for method in self.result["diagnostic"]["methods"]:
            self.assertIn("stress-te-03", method["outputs"])
            self.assertEqual(method["outputs"]["stress-te-03"], [])

    def test_every_output_span_is_source_aligned(self):
        diagnostic = self.result["diagnostic"]
        for method in diagnostic["methods"]:
            for target_id, spans in method["outputs"].items():
                text = TARGETS[target_id]
                for span in spans:
                    self.assertEqual(text[span["start"]:span["end"]], span["surface"])
                    self.assertGreater(span["end"], span["start"])
                    self.assertFalse(any(
                        char.isspace() or char in "，。！？；：、,.!?;:"
                        for char in span["surface"]
                    ))

    def test_stress_fixture_makes_no_quality_or_p2_claim(self):
        scope = self.result["study_scope"]
        self.assertEqual(scope["tier"], "SYNTHETIC_CONTROLLED_METHOD_DISCRIMINATION_DIAGNOSTIC")
        self.assertFalse(scope["p2_eligible"])
        self.assertFalse(scope["natural_source_material"])
        self.assertFalse(scope["gold_labels_used"])
        self.assertFalse(scope["human_review_performed"])
        self.assertFalse(scope["linguistic_correctness_established"])
        self.assertFalse(scope["method_superiority_established"])
        self.assertFalse(scope["winner_selected"])

    def test_run_is_deterministic(self):
        second = run_synthetic_stress_diagnostic()
        self.assertEqual(self.result["fixture"]["sha256"], second["fixture"]["sha256"])
        self.assertEqual(
            [row["output_sha256"] for row in self.result["diagnostic"]["methods"]],
            [row["output_sha256"] for row in second["diagnostic"]["methods"]],
        )


if __name__ == "__main__":
    unittest.main()
