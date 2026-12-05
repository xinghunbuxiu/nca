import unittest

from nca.segmentation03_feedback import OccurrenceFeedback, OccurrenceFeedbackLedger
from nca.segmentation05_source_consensus import audit_occurrence_evidence


class Segmentation05SourceConsensusTests(unittest.TestCase):
    def setUp(self):
        self.ledger = OccurrenceFeedbackLedger({"obs-a": "甲乙丙丁"})

    def append(self, judgment, source, event_id=None):
        sequence = len(self.ledger.events()) + 1
        return self.ledger.append(OccurrenceFeedback(
            event_id or f"event-{sequence}", sequence, "obs-a", 0, 2,
            judgment, source, "controlled synthetic response",
        ))

    def audit(self):
        return audit_occurrence_evidence(self.ledger.events(), "obs-a", 0, 2)

    def test_one_source_wrong_answer_is_not_detectable_from_agreement_alone(self):
        self.append("UNIT_HERE", "source-A")
        result = self.audit()
        self.assertEqual(result["status"], "SINGLE_SOURCE_SUPPORT")
        self.assertFalse(result["independent_corroboration"])
        self.assertEqual(result["source_count"], 1)

    def test_repeated_answers_from_same_source_are_not_independent(self):
        self.append("UNIT_HERE", "source-A")
        self.append("UNIT_HERE", "source-A")
        result = self.audit()
        self.assertEqual(result["event_count"], 2)
        self.assertEqual(result["source_count"], 1)
        self.assertEqual(result["status"], "SINGLE_SOURCE_SUPPORT")
        self.assertFalse(result["independent_corroboration"])

    def test_independent_agreement_is_reported_but_not_promoted_to_truth(self):
        self.append("UNIT_HERE", "source-A")
        self.append("UNIT_HERE", "source-B")
        result = self.audit()
        self.assertEqual(result["status"], "MULTI_SOURCE_SUPPORT")
        self.assertTrue(result["independent_corroboration"])
        self.assertEqual(result["support_sources"], ["source-A", "source-B"])

    def test_cross_source_contradiction_is_preserved_as_conflict(self):
        self.append("UNIT_HERE", "source-A")
        self.append("NOT_UNIT_HERE", "source-B")
        result = self.audit()
        self.assertEqual(result["status"], "CONFLICT")
        self.assertEqual(result["support_sources"], ["source-A"])
        self.assertEqual(result["rejection_sources"], ["source-B"])
        self.assertFalse(result["independent_corroboration"])

    def test_unsure_is_not_converted_to_rejection(self):
        self.append("UNSURE", "source-A")
        result = self.audit()
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertEqual(result["unsure_sources"], ["source-A"])
        self.assertEqual(result["rejection_sources"], [])

    def test_same_surface_other_context_is_not_consulted(self):
        self.ledger = OccurrenceFeedbackLedger({
            "obs-a": "甲乙丙丁", "obs-b": "甲乙丙丁",
        })
        self.append("UNIT_HERE", "source-A")
        result = audit_occurrence_evidence(self.ledger.events(), "obs-b", 0, 2)
        self.assertEqual(result["status"], "UNREVIEWED")
        self.assertEqual(result["source_count"], 0)

    def test_rejects_invalid_event_types_and_spans(self):
        with self.assertRaisesRegex(ValueError, "OccurrenceFeedback"):
            audit_occurrence_evidence([{"judgment": "UNIT_HERE"}], "obs-a", 0, 2)
        with self.assertRaisesRegex(ValueError, "invalid occurrence span"):
            audit_occurrence_evidence([], "obs-a", 2, 1)


if __name__ == "__main__":
    unittest.main()
