import copy
import unittest

from nca.segmentation10_adjudication_ledger import (
    append_adjudication, prepare_inquiry_manifest, summarize_adjudications,
    validate_ledger,
)


def manifest():
    policy = {
        "schema_version": 1,
        "adjudicator_packets": [
            {"inquiry_id": "q1", "target_id": "t1", "raw_text": "原始表达",
             "question": "独立判断", "source_responses_hidden": True},
            {"inquiry_id": "q2", "target_id": "t2", "raw_text": "另一表达",
             "question": "独立判断", "source_responses_hidden": True},
        ],
    }
    return prepare_inquiry_manifest(policy)


class Segmentation10AdjudicationLedgerTests(unittest.TestCase):
    def test_answer_is_bound_to_committed_inquiry_digest_and_target(self):
        m = manifest()
        events = append_adjudication(m, [], inquiry_id="q1", adjudicator_id="human-a",
                                    answer="UNIT", event_id="e1")
        self.assertEqual(events[0]["target_id"], "t1")
        self.assertEqual(events[0]["inquiry_manifest_digest"], m["inquiry_manifest_digest"])
        validate_ledger(m, events)

    def test_unknown_inquiry_and_invalid_answer_rejected(self):
        m = manifest()
        with self.assertRaises(ValueError):
            append_adjudication(m, [], inquiry_id="unknown", adjudicator_id="a",
                                answer="UNIT", event_id="e")
        with self.assertRaises(ValueError):
            append_adjudication(m, [], inquiry_id="q1", adjudicator_id="a",
                                answer="MAYBE", event_id="e")

    def test_same_adjudicator_cannot_answer_same_inquiry_twice(self):
        m = manifest()
        events = append_adjudication(m, [], inquiry_id="q1", adjudicator_id="a",
                                    answer="UNIT", event_id="e1")
        with self.assertRaises(ValueError):
            append_adjudication(m, events, inquiry_id="q1", adjudicator_id="a",
                                answer="NOT_UNIT", event_id="e2")

    def test_different_adjudicators_disagreeing_remain_conflict(self):
        m = manifest()
        events = append_adjudication(m, [], inquiry_id="q1", adjudicator_id="a",
                                    answer="UNIT", event_id="e1")
        events = append_adjudication(m, events, inquiry_id="q1", adjudicator_id="b",
                                    answer="NOT_UNIT", event_id="e2")
        summary = summarize_adjudications(m, events)
        self.assertEqual(summary["inquiries"]["q1"]["status"], "CONFLICT")
        self.assertFalse(summary["source_calibration_updated"])

    def test_unsure_is_unknown_and_not_rejection(self):
        m = manifest()
        events = append_adjudication(m, [], inquiry_id="q1", adjudicator_id="a",
                                    answer="UNSURE", event_id="e1")
        self.assertEqual(summarize_adjudications(m, events)["inquiries"]["q1"]["status"], "UNKNOWN")

    def test_agreement_is_not_promoted_to_truth(self):
        m = manifest()
        events = append_adjudication(m, [], inquiry_id="q1", adjudicator_id="a",
                                    answer="UNIT", event_id="e1")
        events = append_adjudication(m, events, inquiry_id="q1", adjudicator_id="b",
                                    answer="UNIT", event_id="e2")
        result = summarize_adjudications(m, events)["inquiries"]["q1"]
        self.assertEqual(result["status"], "MULTI_ADJUDICATOR_AGREEMENT_NOT_PROOF_OF_TRUTH")
        self.assertFalse(result["eligible_as_trusted_gold"])

    def test_event_log_is_append_only_hash_chained_and_tamper_evident(self):
        m = manifest()
        events = append_adjudication(m, [], inquiry_id="q1", adjudicator_id="a",
                                    answer="UNIT", event_id="e1")
        events = append_adjudication(m, events, inquiry_id="q2", adjudicator_id="b",
                                    answer="NOT_UNIT", event_id="e2")
        validate_ledger(m, events)
        tampered = copy.deepcopy(events)
        tampered[0]["answer"] = "NOT_UNIT"
        with self.assertRaises(ValueError):
            validate_ledger(m, tampered)

    def test_manifest_tampering_is_detected(self):
        m = manifest()
        tampered = copy.deepcopy(m)
        tampered["inquiries"][0]["target_id"] = "forged"
        with self.assertRaises(ValueError):
            validate_ledger(tampered, [])

    def test_duplicate_event_id_rejected(self):
        m = manifest()
        events = append_adjudication(m, [], inquiry_id="q1", adjudicator_id="a",
                                    answer="UNIT", event_id="e1")
        with self.assertRaises(ValueError):
            append_adjudication(m, events, inquiry_id="q2", adjudicator_id="b",
                                answer="UNIT", event_id="e1")


if __name__ == "__main__":
    unittest.main()
