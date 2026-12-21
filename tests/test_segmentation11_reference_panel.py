import copy
import json
import tempfile
import unittest

from experiments.segmentation11_reference_panel import (
    ReferencePanelError, prepare_panel, make_submission,
    prepare_resolution_packet, evaluate_panel, append_ledger_event,
    DurableReferencePanelLedger,
)

ITEMS = [
    {"item_id": "i1", "context_family_id": "f1", "raw_text": "词组甲", "context": "完整上下文甲"},
    {"item_id": "i2", "context_family_id": "f2", "raw_text": "词组乙", "context": "完整上下文乙"},
    {"item_id": "i3", "context_family_id": "f3", "raw_text": "词组丙", "context": "完整上下文丙"},
]


def responses(decisions):
    return {item["item_id"]: {"decision": decisions[item["item_id"]], "rationale": "依据完整上下文"}
            for item in ITEMS}


class Segmentation11ReferencePanelTests(unittest.TestCase):
    def setUp(self):
        self.prepared = prepare_panel(
            items=ITEMS, reviewer_ids=["reviewer-a", "reviewer-b"],
            third_reviewer_id="reviewer-c", protocol_version="SEG11-UNIT-01",
            randomization_seed=731,
        )
        self.a = make_submission(packet=self.prepared["reviewer_packets"]["reviewer-a"],
                                 responses=responses({"i1": "UNIT", "i2": "AMBIGUOUS", "i3": "UNKNOWN"}))
        self.b = make_submission(packet=self.prepared["reviewer_packets"]["reviewer-b"],
                                 responses=responses({"i1": "UNIT", "i2": "NOT_UNIT", "i3": "UNKNOWN"}))

    def test_reviewer_packets_are_separate_and_hide_peer_and_reference_data(self):
        packets = self.prepared["reviewer_packets"]
        for reviewer, packet in packets.items():
            self.assertEqual(packet["reviewer_id"], reviewer)
            self.assertNotIn("reviewer-a", str(packet["items"]))
            self.assertNotIn("reviewer-b", str(packet["items"]))
            self.assertNotIn("answer_key", str(packet))
            self.assertNotIn("reference", str(packet))
        self.assertEqual(packets["reviewer-a"]["packet_sha256"],
                         packets["reviewer-a"]["packet_sha256"])

    def test_same_decision_is_agreement_not_reference(self):
        b = make_submission(packet=self.prepared["reviewer_packets"]["reviewer-b"],
                            responses=responses({"i1": "UNIT", "i2": "AMBIGUOUS", "i3": "UNKNOWN"}))
        result = evaluate_panel(prepared=self.prepared, sealed_submissions=[self.a, b])
        self.assertEqual(result["items"]["i1"]["panel_status"], "PANEL_AGREEMENT_NOT_REFERENCE")
        self.assertEqual(result["items"]["i1"]["reference_status"], "NOT_PROMOTED")
        self.assertEqual(result["adjudicated_reference_count"], 0)

    def test_disagreement_is_not_resolved_by_majority_vote(self):
        result = evaluate_panel(prepared=self.prepared, sealed_submissions=[self.a, self.b])
        self.assertEqual(result["items"]["i2"]["panel_status"], "DISAGREEMENT_REQUIRES_THIRD_REVIEW")
        self.assertEqual(result["items"]["i2"]["reference_status"], "NOT_PROMOTED")

    def test_third_reviewer_receives_only_disputed_items_and_no_peer_answers(self):
        packet = prepare_resolution_packet(prepared=self.prepared, sealed_submissions=[self.a, self.b])
        self.assertEqual({x["item_id"] for x in packet["items"]}, {"i2"})
        self.assertNotIn("reviewer-a", str(packet["items"]))
        submission = make_submission(packet=packet, responses={
            "i2": {"decision": "AMBIGUOUS", "rationale": "两种边界均有上下文支持"}
        })
        result = evaluate_panel(prepared=self.prepared, sealed_submissions=[self.a, self.b],
                                resolution_submission=submission)
        self.assertEqual(result["items"]["i2"]["panel_status"], "AMBIGUOUS_PRESERVED")
        self.assertEqual(result["items"]["i2"]["reference_status"], "NOT_PROMOTED")

    def test_unknown_and_ambiguous_are_not_forced_into_binary_labels(self):
        packet = prepare_resolution_packet(prepared=self.prepared, sealed_submissions=[self.a, self.b])
        submission = make_submission(packet=packet, responses={
            "i2": {"decision": "UNKNOWN", "rationale": "上下文证据不足"}
        })
        result = evaluate_panel(prepared=self.prepared, sealed_submissions=[self.a, self.b],
                                resolution_submission=submission)
        self.assertEqual(result["items"]["i2"]["panel_status"], "UNKNOWN_PRESERVED")

    def test_incomplete_or_cross_assigned_submission_is_rejected(self):
        bad = copy.deepcopy(self.a)
        bad["responses"].pop()
        bad_core = {k: v for k, v in bad.items() if k != "submission_sha256"}
        from experiments.segmentation11_reference_panel import _digest
        bad["submission_sha256"] = _digest(bad_core)
        with self.assertRaisesRegex(ReferencePanelError, "incomplete"):
            evaluate_panel(prepared=self.prepared, sealed_submissions=[bad, self.b])

    def test_ledger_is_append_only_and_tamper_evident(self):
        ledger = append_ledger_event([], {"type": "REVIEW_SUBMITTED", "submission": self.a["submission_sha256"]})
        second = append_ledger_event(ledger, {"type": "REVIEW_SUBMITTED", "submission": self.b["submission_sha256"]})
        self.assertEqual(len(ledger), 1)
        self.assertEqual(len(second), 2)
        tampered = copy.deepcopy(second)
        tampered[0]["event"]["type"] = "REWRITTEN"
        with self.assertRaisesRegex(ReferencePanelError, "digest mismatch"):
            append_ledger_event(tampered, {"type": "LATE_EVENT"})

    def test_duplicate_item_and_reviewer_assignment_rejected(self):
        with self.assertRaisesRegex(ReferencePanelError, "unique"):
            prepare_panel(items=ITEMS + [ITEMS[0]], reviewer_ids=["a", "b"],
                          third_reviewer_id="c", protocol_version="v1", randomization_seed=1)
        with self.assertRaisesRegex(ReferencePanelError, "distinct"):
            prepare_panel(items=ITEMS, reviewer_ids=["a", "b"],
                          third_reviewer_id="b", protocol_version="v1", randomization_seed=1)

    def test_durable_ledger_survives_restart_and_retries_idempotently(self):
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/panel-ledger.json"
            first = DurableReferencePanelLedger(path)
            event = {"type": "AUDIT_NOTE",
                     "submission_sha256": self.a["submission_sha256"]}
            stored = first.append(event_id="event-001", event=event)
            restarted = DurableReferencePanelLedger(path)
            replay = restarted.append(event_id="event-001", event=event)
            snapshot = restarted.snapshot()
            self.assertEqual(stored, replay)
            self.assertEqual(len(snapshot["events"]), 1)
            self.assertEqual(snapshot["events"][0]["event"]["event_id"], "event-001")

    def test_durable_ledger_records_panel_submission_and_evaluation_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableReferencePanelLedger(directory + "/panel-ledger.json")
            prepared_event = ledger.record_panel_prepared(self.prepared)
            with self.assertRaisesRegex(ReferencePanelError, "both primary reviews"):
                ledger.record_evaluation(evaluate_panel(
                    prepared=self.prepared, sealed_submissions=[self.a, self.b]))
            a_event = ledger.record_submission(self.a)
            with self.assertRaisesRegex(ReferencePanelError, "both primary reviews"):
                ledger.record_evaluation(evaluate_panel(
                    prepared=self.prepared, sealed_submissions=[self.a, self.b]))
            b_event = ledger.record_submission(self.b)
            resolution_packet = prepare_resolution_packet(
                prepared=self.prepared, sealed_submissions=[self.a, self.b])
            resolution = make_submission(packet=resolution_packet, responses={
                "i2": {"decision": "AMBIGUOUS", "rationale": "保留多种解释"}
            })
            resolution_event = ledger.record_resolution_submission(
                prepared=self.prepared, primary_submissions=[self.a, self.b],
                resolution_submission=resolution)
            result = evaluate_panel(prepared=self.prepared, sealed_submissions=[self.a, self.b],
                                    resolution_submission=resolution)
            evaluation_event = ledger.record_evaluation(result)
            snapshot = ledger.snapshot()
            self.assertEqual(prepared_event["event"]["type"], "PANEL_PREPARED")
            self.assertEqual(a_event["event"]["type"], "REVIEW_SUBMITTED")
            self.assertEqual(b_event["event"]["type"], "REVIEW_SUBMITTED")
            self.assertEqual(resolution_event["event"]["type"], "THIRD_PARTY_REVIEW_SUBMITTED")
            self.assertEqual(evaluation_event["event"]["type"], "PANEL_EVALUATED")
            self.assertEqual([row["sequence"] for row in snapshot["events"]], [1, 2, 3, 4, 5])
            self.assertEqual(snapshot["events"][1]["event"]["submission"]["submission_sha256"],
                             self.a["submission_sha256"])

    def test_durable_ledger_rejects_replacement_after_primary_seal(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableReferencePanelLedger(directory + "/panel-ledger.json")
            ledger.record_panel_prepared(self.prepared)
            ledger.record_submission(self.a)
            replacement = make_submission(
                packet=self.prepared["reviewer_packets"]["reviewer-a"],
                responses=responses({"i1": "NOT_UNIT", "i2": "AMBIGUOUS", "i3": "UNKNOWN"}),
            )
            with self.assertRaisesRegex(ReferencePanelError, "already sealed"):
                ledger.record_submission(replacement)

    def test_durable_evaluation_must_match_sealed_review_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableReferencePanelLedger(directory + "/panel-ledger.json")
            ledger.record_panel_prepared(self.prepared)
            ledger.record_submission(self.a)
            ledger.record_submission(self.b)
            packet = prepare_resolution_packet(prepared=self.prepared,
                                               sealed_submissions=[self.a, self.b])
            resolution = make_submission(packet=packet, responses={
                "i2": {"decision": "AMBIGUOUS", "rationale": "保留多种解释"}
            })
            ledger.record_resolution_submission(
                prepared=self.prepared, primary_submissions=[self.a, self.b],
                resolution_submission=resolution)
            result = evaluate_panel(prepared=self.prepared, sealed_submissions=[self.a, self.b],
                                    resolution_submission=resolution)
            result["items"]["i2"]["panel_status"] = "FALSELY_RESOLVED"
            with self.assertRaisesRegex(ReferencePanelError, "does not match"):
                ledger.record_evaluation(result)

    def test_agreement_only_panel_can_be_evaluated_without_third_reviewer(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableReferencePanelLedger(directory + "/panel-ledger.json")
            ledger.record_panel_prepared(self.prepared)
            same = make_submission(
                packet=self.prepared["reviewer_packets"]["reviewer-b"],
                responses=responses({"i1": "UNIT", "i2": "AMBIGUOUS", "i3": "UNKNOWN"}),
            )
            ledger.record_submission(self.a)
            ledger.record_submission(same)
            result = evaluate_panel(prepared=self.prepared, sealed_submissions=[self.a, same])
            event = ledger.record_evaluation(result)
            self.assertEqual(event["event"]["type"], "PANEL_EVALUATED")

    def test_durable_evaluation_rejects_missing_third_party_disposition(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableReferencePanelLedger(directory + "/panel-ledger.json")
            ledger.record_panel_prepared(self.prepared)
            ledger.record_submission(self.a)
            ledger.record_submission(self.b)
            result = evaluate_panel(prepared=self.prepared, sealed_submissions=[self.a, self.b])
            with self.assertRaisesRegex(ReferencePanelError, "third-party review"):
                ledger.record_evaluation(result)

    def test_durable_ledger_requires_prepared_panel_before_primary_submission(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableReferencePanelLedger(directory + "/panel-ledger.json")
            with self.assertRaisesRegex(ReferencePanelError, "does not match"):
                ledger.record_submission(self.a)

    def test_public_append_cannot_bypass_protected_panel_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableReferencePanelLedger(directory + "/panel-ledger.json")
            for event_type in ("PANEL_PREPARED", "REVIEW_SUBMITTED",
                               "THIRD_PARTY_REVIEW_SUBMITTED", "PANEL_EVALUATED"):
                with self.subTest(event_type=event_type):
                    with self.assertRaisesRegex(ReferencePanelError, "gated recording methods"):
                        ledger.append(event_id="bypass-" + event_type,
                                      event={"type": event_type})

    def test_durable_ledger_rejects_event_id_payload_reuse(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = DurableReferencePanelLedger(directory + "/panel-ledger.json")
            ledger.append(event_id="event-001", event={"type": "AUDIT_NOTE"})
            with self.assertRaisesRegex(ReferencePanelError, "different payload"):
                ledger.append(event_id="event-001", event={"type": "REVIEW_RETRACTED"})

    def test_durable_ledger_detects_persisted_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/panel-ledger.json"
            ledger = DurableReferencePanelLedger(path)
            ledger.append(event_id="event-001", event={"type": "REVIEW_SUBMITTED"})
            with open(path, "r", encoding="utf-8") as stream:
                state = json.load(stream)
            state["events"][0]["event"]["type"] = "REWRITTEN"
            with open(path, "w", encoding="utf-8") as stream:
                json.dump(state, stream)
            with self.assertRaisesRegex(ReferencePanelError, "digest mismatch"):
                DurableReferencePanelLedger(path).snapshot()


if __name__ == "__main__":
    unittest.main()
