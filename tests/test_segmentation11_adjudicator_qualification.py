import unittest

from experiments.segmentation11_adjudicator_qualification import (
    QualificationError, prepare_qualification, evaluate_qualification,
)


POLICY = {
    "protocol_version": "SEG11-UNIT-01",
    "language_scope": "zh-CN unit-boundary annotation",
    "min_items": 15,
    "min_per_class": 5,
    "min_exact_agreement": 0.8,
    "min_ambiguity_preservation": 1.0,
    "max_false_certainty": 0.0,
}
ITEMS = [
    {"item_id": "q1", "context_family_id": "f1", "raw_text": "词组甲",
     "context": "完整上下文甲", "item_class": "UNAMBIGUOUS"},
    {"item_id": "q2", "context_family_id": "f2", "raw_text": "词组乙",
     "context": "上下文存在两种有效边界", "item_class": "MULTI_VALID"},
    {"item_id": "q3", "context_family_id": "f3", "raw_text": "词组丙",
     "context": "上下文不足以确定边界", "item_class": "UNKNOWN"},
]
REFERENCES = {"q1": "UNIT", "q2": "AMBIGUOUS", "q3": "UNSURE"}


class Segmentation11QualificationTests(unittest.TestCase):
    def setUp(self):
        self.prepared = prepare_qualification(
            items=ITEMS, references=REFERENCES, policy=POLICY,
            target_item_ids=["t1"], target_context_family_ids=["tf1"],
        )

    def test_blind_packet_contains_no_answer_key_or_target_data(self):
        packet = self.prepared["blind_packet"]
        self.assertNotIn("references", packet)
        self.assertNotIn("answer_key", packet)
        self.assertNotIn("t1", str(packet))
        self.assertNotIn("tf1", str(packet))

    def test_exact_answer_key_digest_and_policy_are_bound(self):
        items, references = [], {}
        for index in range(5):
            for klass, answer in (("UNAMBIGUOUS", "UNIT"), ("MULTI_VALID", "AMBIGUOUS"), ("UNKNOWN", "UNSURE")):
                item_id = "q-" + klass.lower() + "-" + str(index)
                items.append({"item_id": item_id, "context_family_id": "family-" + item_id,
                              "raw_text": "sample " + item_id, "context": "full context " + item_id,
                              "item_class": klass})
                references[item_id] = answer
        prepared = prepare_qualification(items=items, references=references, policy=POLICY,
                                         target_item_ids=["target-1"], target_context_family_ids=["target-family-1"])
        result = evaluate_qualification(prepared=prepared, answers=references, references=references,
                                        adjudicator_id="reviewer-a")
        self.assertEqual(result["qualification_status"], "PASS")
        self.assertFalse(result["target_outcomes_used"])
        self.assertFalse(result["independence_established"])

    def test_false_certainty_on_unknown_fails_gate(self):
        items, references, answers = [], {}, {}
        for index in range(5):
            for klass, expected, actual in (
                ("UNAMBIGUOUS", "UNIT", "UNIT"),
                ("MULTI_VALID", "AMBIGUOUS", "AMBIGUOUS"),
                ("UNKNOWN", "UNSURE", "UNIT" if index == 0 else "UNSURE"),
            ):
                item_id = "failure-" + klass.lower() + "-" + str(index)
                items.append({
                    "item_id": item_id,
                    "context_family_id": "family-" + item_id,
                    "raw_text": "sample " + item_id,
                    "context": "full context " + item_id,
                    "item_class": klass,
                })
                references[item_id] = expected
                answers[item_id] = actual
        prepared = prepare_qualification(
            items=items, references=references, policy=POLICY,
            target_item_ids=["target-failure"],
            target_context_family_ids=["target-family-failure"],
        )
        result = evaluate_qualification(
            prepared=prepared, answers=answers, references=references,
            adjudicator_id="reviewer-a",
        )
        self.assertEqual(result["qualification_status"], "FAIL")
        self.assertEqual(result["sample"]["total"], 15)
        self.assertEqual(result["metrics"]["false_certainty_rate_unknown"], 0.2)

    def test_undersized_or_missing_class_is_insufficient_not_pass(self):
        policy = {**POLICY, "min_items": 16}
        prepared = prepare_qualification(
            items=ITEMS, references=REFERENCES, policy=policy,
            target_item_ids=[], target_context_family_ids=[],
        )
        result = evaluate_qualification(
            prepared=prepared, answers=REFERENCES, references=REFERENCES,
            adjudicator_id="reviewer-a",
        )
        self.assertEqual(result["qualification_status"], "INSUFFICIENT_QUALIFICATION_SAMPLE")

    def test_target_and_qualification_families_must_be_disjoint(self):
        with self.assertRaisesRegex(QualificationError, "disjoint"):
            prepare_qualification(
                items=ITEMS, references=REFERENCES, policy=POLICY,
                target_item_ids=["q1"], target_context_family_ids=[],
            )

    def test_target_payload_is_rejected_not_scored(self):
        with self.assertRaisesRegex(QualificationError, "target payload"):
            evaluate_qualification(
                prepared=self.prepared, answers=REFERENCES, references=REFERENCES,
                adjudicator_id="reviewer-a", target_payload={"target_label": "UNIT"},
            )

    def test_tampered_reference_or_policy_is_rejected(self):
        with self.assertRaisesRegex(QualificationError, "reference set digest"):
            evaluate_qualification(
                prepared=self.prepared, answers=REFERENCES,
                references={**REFERENCES, "q1": "NOT_UNIT"},
                adjudicator_id="reviewer-a",
            )
        altered = {**self.prepared, "policy": {**POLICY, "min_exact_agreement": 0.0}}
        with self.assertRaisesRegex(QualificationError, "policy digest"):
            evaluate_qualification(
                prepared=altered, answers=REFERENCES, references=REFERENCES,
                adjudicator_id="reviewer-a",
            )

    def test_answers_must_cover_each_item_once(self):
        with self.assertRaisesRegex(QualificationError, "exactly once"):
            evaluate_qualification(
                prepared=self.prepared, answers={"q1": "UNIT"},
                references=REFERENCES, adjudicator_id="reviewer-a",
            )


if __name__ == "__main__":
    unittest.main()
