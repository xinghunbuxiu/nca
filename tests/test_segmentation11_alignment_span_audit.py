import unittest

from experiments.segmentation11_alignment_span_audit import audit_expected_spans


class Segmentation11AlignmentSpanAuditTests(unittest.TestCase):
    def test_counts_expected_span_recovery_and_off_target_noise(self):
        generated = {
            "targets": {
                "a": {
                    "text": "新云舟旧",
                    "hypotheses": [
                        {"start": 0, "end": 3, "candidate": "云舟", "inspection_rank": 2},
                        {"start": 1, "end": 3, "candidate": "云舟", "inspection_rank": 1},
                        {"start": 1, "end": 4, "candidate": "云舟", "inspection_rank": 3},
                    ],
                },
                "b": {
                    "text": "青石新桥",
                    "hypotheses": [
                        {"start": 0, "end": 4, "candidate": "青石桥", "inspection_rank": 1},
                        {"start": 0, "end": 2, "candidate": "青石桥", "inspection_rank": 2},
                    ],
                },
            }
        }
        audit = audit_expected_spans(generated, {"a": (1, 3), "b": (0, 4)})
        self.assertEqual(audit["target_count"], 2)
        self.assertEqual(audit["expected_span_hypothesis_count"], 2)
        self.assertEqual(audit["off_target_hypothesis_count"], 3)
        self.assertEqual(audit["targets_missing_expected_span"], 0)
        self.assertFalse(audit["expected_spans_passed_to_generator"])
        self.assertEqual(audit["targets_expected_span_top_rank"], 2)
        self.assertEqual(audit["per_target"]["a"]["best_inspection_rank"], 1)

    def test_rejects_missing_or_invalid_span_metadata(self):
        with self.assertRaises(ValueError):
            audit_expected_spans({"targets": {"a": {"text": "abc", "hypotheses": []}}}, {})
        with self.assertRaises(ValueError):
            audit_expected_spans({"targets": {"a": {"text": "abc", "hypotheses": []}}}, {"a": (2, 4)})


if __name__ == "__main__":
    unittest.main()
