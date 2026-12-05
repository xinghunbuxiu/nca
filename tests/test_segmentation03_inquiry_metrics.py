import unittest

from nca.segmentation03_inquiry_metrics import (
    entropy_bits, minimum_answer_bits, score_inquiry_cases,
)


class Segmentation03InquiryMetricsTests(unittest.TestCase):
    def test_binary_entropy_and_option_capacity(self):
        self.assertAlmostEqual(entropy_bits({"a": 0.5, "b": 0.5}), 1.0)
        self.assertAlmostEqual(minimum_answer_bits(4), 2.0)
        self.assertEqual(entropy_bits({"a": 1.0, "b": 0.0}), 0.0)

    def test_s2_capacity_is_not_mistaken_for_information_gain(self):
        result = score_inquiry_cases([{
            "prior": {"a": 0.5, "b": 0.5},
            "posterior": {"a": 1.0, "b": 0.0},
            "predicted": "a", "gold": ["a"],
            "answer_option_count": 2, "inquiry_count": 1,
        }])
        self.assertEqual(result["mean_answer_capacity_bits"], 1.0)
        self.assertEqual(result["mean_uncertainty_reduction_bits"], 1.0)
        self.assertEqual(result["accuracy_all_cases"], 1.0)

    def test_abstention_is_not_counted_as_correct(self):
        result = score_inquiry_cases([{
            "prior": {"a": 0.5, "b": 0.5},
            "posterior": {"a": 0.5, "b": 0.5},
            "predicted": None, "gold": ["a"],
            "answer_option_count": 1, "inquiry_count": 0,
        }])
        self.assertEqual(result["accuracy_all_cases"], 0.0)
        self.assertEqual(result["coverage"], 0.0)
        self.assertIsNone(result["selective_accuracy"])
        self.assertEqual(result["abstention_cases"], 1)

    def test_confident_wrong_answer_is_false_certainty(self):
        result = score_inquiry_cases([{
            "prior": {"a": 0.5, "b": 0.5},
            "posterior": {"a": 1.0, "b": 0.0},
            "predicted": "a", "gold": ["b"],
            "answer_option_count": 2, "inquiry_count": 1,
        }])
        self.assertEqual(result["false_certainty_cases"], 1)
        self.assertEqual(result["accuracy_all_cases"], 0.0)

    def test_rejects_invalid_probability_and_schema(self):
        with self.assertRaises(ValueError):
            entropy_bits({"a": 0.7, "b": 0.7})
        with self.assertRaises(ValueError):
            minimum_answer_bits(0)
        with self.assertRaises(ValueError):
            score_inquiry_cases([{"prior": {"a": 1.0}}])


if __name__ == "__main__":
    unittest.main()
