import unittest

from nca.segmentation04_fixture import generate_segmentation04_validation_fixture, public_payload
from nca.segmentation04_strategies import (
    enumerate_grounded_tilings, s0_no_inquiry, s1_binary_inquiry,
    s2_contrastive_inquiry,
)


class Segmentation04StrategyTests(unittest.TestCase):
    def setUp(self):
        self.payload = public_payload(generate_segmentation04_validation_fixture())

    def test_s0_abstains_without_inquiry(self):
        predictions = s0_no_inquiry(self.payload)
        self.assertEqual(len(predictions), 5)
        self.assertTrue(all(row["selected_spans"] is None for row in predictions))

    def test_tiling_enumerator_rejects_gap(self):
        case = next(x for x in self.payload["cases"] if x["text"] == "甲乙丙丁戊")
        spans = [
            type("Span", (), {"candidate_id": x["candidate_id"],
                              "start": x["start"], "end": x["end"],
                              "evidence_ids": tuple(x["evidence_ids"])})()
            for x in case["candidates"]
        ]
        self.assertEqual(enumerate_grounded_tilings(case["text"], spans), ())

    def test_s1_selects_only_unique_yes_tiling(self):
        case = self.payload["cases"][-1]
        answers = {x["candidate_id"]: "YES" for x in case["candidates"]}
        predictions, _ = s1_binary_inquiry({"cases": [case]}, answers)
        self.assertEqual(predictions[0]["selected_spans"], [[0, 2], [2, 4]])

    def test_s1_preserves_multiple_valid_tilings_as_ambiguity(self):
        case = self.payload["cases"][0]
        answers = {x["candidate_id"]: "YES" for x in case["candidates"]}
        predictions, _ = s1_binary_inquiry({"cases": [case]}, answers)
        self.assertIsNone(predictions[0]["selected_spans"])

    def test_s1_unsure_is_not_treated_as_no(self):
        case = self.payload["cases"][-1]
        answers = {x["candidate_id"]: "UNSURE" for x in case["candidates"]}
        predictions, inquiries = s1_binary_inquiry({"cases": [case]}, answers)
        self.assertIsNone(predictions[0]["selected_spans"])
        self.assertEqual(inquiries, [])

    def test_s2_requires_explicit_listed_alternative(self):
        case = self.payload["cases"][-1]
        _, inquiries = s2_contrastive_inquiry({"cases": [case]}, {})
        option = inquiries[0]["options"][0]
        predictions, _ = s2_contrastive_inquiry({"cases": [case]}, {case["case_id"]: option})
        self.assertEqual(predictions[0]["selected_spans"], [[0, 2], [2, 4]])
        with self.assertRaises(ValueError):
            s2_contrastive_inquiry({"cases": [case]}, {case["case_id"]: "invented"})

    def test_s2_abstains_when_inventory_has_no_complete_tiling(self):
        case = next(x for x in self.payload["cases"] if x["text"] == "甲乙丙丁戊")
        predictions, inquiries = s2_contrastive_inquiry({"cases": [case]}, {})
        self.assertIsNone(predictions[0]["selected_spans"])
        self.assertEqual(inquiries, [])

    def test_contexts_are_processed_independently(self):
        cases = [x for x in self.payload["cases"] if x["text"] == "山海风铃"]
        self.assertEqual(len(cases), 2)
        first, second = cases
        answers = {x["candidate_id"]: ("YES" if (x["start"], x["end"]) in {(0, 3), (3, 4)} else "NO") for x in first["candidates"]}
        answers.update({x["candidate_id"]: "NO" for x in second["candidates"]})
        predictions, _ = s1_binary_inquiry({"cases": cases}, answers)
        self.assertEqual(predictions[0]["selected_spans"], [[0, 3], [3, 4]])
        self.assertIsNone(predictions[1]["selected_spans"])

    def test_strategy_rejects_untrusted_surface_mismatch(self):
        case = dict(self.payload["cases"][-1])
        case["candidates"] = [dict(case["candidates"][0], surface="wrong")]
        with self.assertRaises(ValueError):
            s1_binary_inquiry({"cases": [case]}, {})


if __name__ == "__main__":
    unittest.main()
