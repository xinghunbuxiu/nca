import unittest

from nca.frame_contrast_learner import FrameContrastLearner


class FrameContrastLearnerTests(unittest.TestCase):
    def test_reports_both_observed_orders_without_assigning_roles(self):
        report = {
            "frames": [{
                "frame_id": 0, "center_candidate": "咬",
                "left_gap": "", "right_gap": "",
                "ordered_outer_pairs": [["狗", "人"], ["人", "狗"]],
            }]
        }
        result = FrameContrastLearner().fit(report)
        self.assertEqual(result["order_reversal_count"], 1)
        contrast = result["contrasts"][0]
        self.assertEqual(contrast["contrast_type"], "ORDER_REVERSAL")
        self.assertEqual(contrast["semantic_interpretation"], "UNRESOLVED")

    def test_reports_gap_variation_for_same_ordered_pair(self):
        report = {
            "frames": [
                {"frame_id": 0, "center_candidate": "喜欢", "left_gap": "", "right_gap": "",
                 "ordered_outer_pairs": [["甲", "乙"], ["丙", "丁"]]},
                {"frame_id": 1, "center_candidate": "喜欢", "left_gap": "不", "right_gap": "",
                 "ordered_outer_pairs": [["甲", "乙"]]},
                {"frame_id": 2, "center_candidate": "喜欢", "left_gap": "很", "right_gap": "",
                 "ordered_outer_pairs": [["甲", "乙"]]},
            ]
        }
        result = FrameContrastLearner().fit(report)
        self.assertEqual(result["gap_variation_count"], 1)
        contrast = next(x for x in result["contrasts"]
                        if x["contrast_type"] == "CONSTRUCTION_GAP_VARIATION")
        self.assertEqual(
            {x["left_gap"] for x in contrast["gap_signatures"]},
            {"", "不", "很"},
        )
        self.assertEqual(contrast["scope_interpretation"], "UNRESOLVED")

    def test_does_not_invent_reverse_order_when_only_one_is_observed(self):
        result = FrameContrastLearner().fit({
            "frames": [{
                "frame_id": 0, "center_candidate": "喜欢",
                "left_gap": "", "right_gap": "",
                "ordered_outer_pairs": [["甲", "乙"]],
            }]
        })
        self.assertEqual(result["order_reversal_count"], 0)

    def test_rejects_malformed_frame_report(self):
        with self.assertRaises(ValueError):
            FrameContrastLearner().fit({"frames": "not-a-list"})


if __name__ == "__main__":
    unittest.main()
