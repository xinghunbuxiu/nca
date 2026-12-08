import unittest
from dataclasses import replace

from nca.claim_frame import ClaimFrame, QuantitativeQualifier


class ClaimFrameTests(unittest.TestCase):
    def frame(self, **changes):
        base = ClaimFrame(
            claim_id="claim-1",
            subject="模型",
            predicate="提高",
            object="准确率",
            polarity="NEGATIVE",
            modality="POSSIBLE",
            conditions=("在样本量充足时",),
            population_scope=None,
            temporal_scope="2024年实验期间",
            quantitative_qualifiers=(QuantitativeQualifier("约 5", "APPROX", "%"),),
            relation_kind="CAUSAL",
            evidence_span_ids=("span-1",),
            unresolved_questions=("准确率的计算口径是什么？",),
        )
        return replace(base, **changes)

    def test_valid_frame_preserves_explicit_unknown_scope(self):
        frame = self.frame()
        frame.validate({"span-1"})
        data = frame.to_dict()
        self.assertIsNone(data["population_scope"])
        self.assertEqual(data["polarity"], "NEGATIVE")
        self.assertEqual(data["quantitative_qualifiers"][0]["unit"], "%")

    def test_unknown_or_unspecified_fields_are_not_guessed(self):
        frame = self.frame(subject=None, predicate=None, object=None,
                           polarity="UNKNOWN", modality="UNKNOWN",
                           conditions=(), population_scope=None, temporal_scope=None,
                           quantitative_qualifiers=(), relation_kind="UNKNOWN")
        frame.validate({"span-1"})
        self.assertIsNone(frame.subject)
        self.assertEqual(frame.relation_kind, "UNKNOWN")

    def test_evidence_reference_must_resolve(self):
        with self.assertRaisesRegex(ValueError, "unknown evidence"):
            self.frame().validate({"another-span"})

    def test_evidence_is_mandatory(self):
        with self.assertRaisesRegex(ValueError, "requires source evidence"):
            self.frame(evidence_span_ids=()).validate()

    def test_duplicate_conditions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicates"):
            self.frame(conditions=("同一条件", "同一条件")).validate()

    def test_invalid_polarity_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "polarity"):
            self.frame(polarity="MAYBE").validate()

    def test_invalid_quantitative_comparator_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "comparator"):
            self.frame(quantitative_qualifiers=(QuantitativeQualifier("5", "MORE"),)).validate()

    def test_blank_scope_is_not_equivalent_to_unknown(self):
        with self.assertRaisesRegex(ValueError, "population_scope"):
            self.frame(population_scope="  ").validate()


if __name__ == "__main__":
    unittest.main()
