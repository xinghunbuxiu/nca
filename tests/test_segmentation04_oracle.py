import unittest
from nca.segmentation04_fixture import generate_segmentation04_validation_fixture, public_payload
from nca.segmentation04_oracle_process import query_segmentation04_oracle
from nca.segmentation04_strategies import s0_no_inquiry, s1_binary_inquiry, s2_contrastive_inquiry
from nca.segmentation04_process import evaluate_segmentation04_predictions
from experiments.run_segmentation04_s0_s1_s2 import _run_s1, _run_s2


class Segmentation04OracleTests(unittest.TestCase):
    def setUp(self):
        self.fixture = generate_segmentation04_validation_fixture()
        self.payload = public_payload(self.fixture)

    def test_oracle_answers_exact_occurrence_and_keeps_incomplete_unknown(self):
        _, inquiries = s1_binary_inquiry(self.payload, {})
        answers = query_segmentation04_oracle(self.fixture, self.payload, inquiries)
        self.assertEqual(len(answers), sum(len(x["candidates"]) for x in self.payload["cases"]))
        incomplete_id = next(x["case_id"] for x in self.payload["cases"] if x["text"] == "甲乙丙丁戊")
        self.assertEqual({x["answer"] for x in answers if x["case_id"] == incomplete_id}, {"UNSURE"})
        self.assertIn("YES", {x["answer"] for x in answers})
        self.assertIn("NO", {x["answer"] for x in answers})
        unique_case = self.payload["cases"][-1]
        accepted_spans = {(0, 2), (2, 4)}
        accepted_ids = {x["candidate_id"] for x in unique_case["candidates"]
                        if (x["start"], x["end"]) in accepted_spans}
        unique_answers = {x["candidate_id"]: x["answer"] for x in answers
                          if x["case_id"] == unique_case["case_id"]}
        self.assertTrue(all(unique_answers[x] == "YES" for x in accepted_ids))

    def test_oracle_does_not_expose_hidden_fields(self):
        _, inquiries = s1_binary_inquiry(self.payload, {})
        result = query_segmentation04_oracle(self.fixture, self.payload, inquiries)
        self.assertTrue(all(set(x) == {"case_id", "candidate_id", "answer"} for x in result))

    def test_s1_and_s2_runs_use_only_response_messages(self):
        p1, q1, r1, a1 = _run_s1(self.fixture, self.payload)
        p2, q2, r2, a2 = _run_s2(self.fixture, self.payload)
        self.assertEqual(len(q1), sum(len(x["candidates"]) for x in self.payload["cases"]))
        self.assertEqual(len(r1), 0)
        self.assertEqual(len(r2), 0)
        self.assertTrue(all(set(x) == {"case_id", "candidate_id", "answer"} for x in a1))
        self.assertTrue(all(set(x) == {"case_id", "answer"} for x in a2))
        self.assertEqual(len(q2), 4)  # incomplete inventory correctly receives no S2 question
        self.assertEqual(len(a2), 4)

    def test_s0_s1_s2_evaluator_aggregates_without_per_case_disclosure(self):
        p0 = s0_no_inquiry(self.payload)
        p1, *_ = _run_s1(self.fixture, self.payload)
        p2, *_ = _run_s2(self.fixture, self.payload)
        m0 = evaluate_segmentation04_predictions(self.fixture, p0)
        m1 = evaluate_segmentation04_predictions(self.fixture, p1)
        m2 = evaluate_segmentation04_predictions(self.fixture, p2)
        self.assertFalse(m0["per_case_results_disclosed"])
        self.assertFalse(m1["per_case_results_disclosed"])
        self.assertFalse(m2["per_case_results_disclosed"])
        self.assertEqual(m0["correct_decisions"], 1)
        self.assertEqual(m1["false_certainty_cases"], 0)
        self.assertEqual(m2["false_certainty_cases"], 0)
        self.assertGreater(m2["correct_decisions"], m0["correct_decisions"])


if __name__ == "__main__":
    unittest.main()
