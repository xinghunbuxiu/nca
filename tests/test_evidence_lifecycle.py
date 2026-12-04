import copy
import unittest

from nca.evidence_lifecycle import EvidenceLifecycle


class EvidenceLifecycleTests(unittest.TestCase):
    def test_retraction_removes_only_selected_evidence_from_active_projection(self):
        ledger = EvidenceLifecycle()
        first = ledger.observe("树属于植物", "source-A")["evidence_id"]
        second = ledger.observe("树属于植物", "source-B")["evidence_id"]

        ledger.retract(first, "source-A withdrew this observation")

        self.assertEqual(ledger.records[0].state, "RETRACTED")
        self.assertEqual(ledger.records[1].state, "ACTIVE")
        answer = ledger.query("树", "IS_A", "植物")
        self.assertEqual(answer["status"], "DIRECT")
        self.assertTrue(answer["proofs"])
        self.assertEqual({fact["source"] for proof in answer["proofs"] for fact in proof["facts"]}, {"source-B"})

    def test_correction_supersedes_without_erasing_original(self):
        ledger = EvidenceLifecycle()
        old_id = ledger.observe("树属于动物", "source-A")["evidence_id"]

        result = ledger.correct(old_id, "树属于植物", "source-A", "taxonomy correction")

        self.assertEqual(result["new_evidence_id"], "ev-000002")
        self.assertEqual(ledger.records[0].state, "SUPERSEDED")
        self.assertEqual(ledger.records[0].superseded_by, "ev-000002")
        self.assertEqual(ledger.query("树", "IS_A", "动物")["status"], "UNKNOWN")
        self.assertEqual(ledger.query("树", "IS_A", "植物")["status"], "DIRECT")

    def test_failed_correction_is_atomic(self):
        ledger = EvidenceLifecycle()
        old_id = ledger.observe("树属于动物", "source-A")["evidence_id"]
        before = ledger.snapshot()

        with self.assertRaises(ValueError):
            ledger.correct(old_id, "也许树可能是植物", "source-A", "uncertain rewrite")

        self.assertEqual(ledger.snapshot(), before)

    def test_retracted_source_does_not_delete_independent_record(self):
        ledger = EvidenceLifecycle()
        a = ledger.observe("植物需要水", "source-A")["evidence_id"]
        ledger.observe("植物需要水", "source-B")
        ledger.retract(a, "withdrawn")

        active = ledger.active_memory().facts
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0].source, "source-B")

    def test_history_and_active_projection_survive_restore(self):
        ledger = EvidenceLifecycle()
        old_id = ledger.observe("树属于动物", "source-A")["evidence_id"]
        ledger.correct(old_id, "树属于植物", "source-B", "corrected classification")

        restored = EvidenceLifecycle.restore(ledger.snapshot())

        self.assertEqual(restored.snapshot(), ledger.snapshot())
        self.assertEqual(restored.query("树", "IS_A", "动物")["status"], "UNKNOWN")
        self.assertEqual(restored.query("树", "IS_A", "植物")["status"], "DIRECT")

    def test_closed_evidence_cannot_be_closed_twice(self):
        ledger = EvidenceLifecycle()
        evidence_id = ledger.observe("树属于植物", "source-A")["evidence_id"]
        ledger.retract(evidence_id, "withdrawn")

        with self.assertRaises(ValueError):
            ledger.retract(evidence_id, "second withdrawal")

    def test_unsupported_observation_is_not_promoted_to_fact(self):
        ledger = EvidenceLifecycle()
        result = ledger.observe("我猜树可能属于动物", "user")

        self.assertIsNone(result["evidence_id"])
        self.assertEqual(ledger.query("树", "IS_A", "动物")["status"], "UNKNOWN")
        self.assertEqual(ledger.events[-1]["type"], "OBSERVATION_REJECTED")


    def test_restore_rejects_missing_supersession_target(self):
        ledger = EvidenceLifecycle()
        old_id = ledger.observe("树属于动物", "source-A")["evidence_id"]
        ledger.correct(old_id, "树属于植物", "source-A", "corrected")
        snapshot = ledger.snapshot()
        snapshot["records"][0]["superseded_by"] = "ev-000099"

        with self.assertRaisesRegex(ValueError, "supersession target"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_supersession_cycle_or_backward_link(self):
        ledger = EvidenceLifecycle()
        first = ledger.observe("树属于动物", "source-A")["evidence_id"]
        ledger.correct(first, "树属于植物", "source-A", "first correction")
        second = ledger.records[1].evidence_id
        ledger.correct(second, "树属于植物", "source-B", "second correction")
        snapshot = ledger.snapshot()
        snapshot["records"][1]["superseded_by"] = first
        snapshot["events"][-1]["new_evidence_id"] = first
        snapshot["events"][-1]["source"] = "source-A"
        snapshot["events"][-1]["statement"] = "树属于动物"

        with self.assertRaisesRegex(ValueError, "supersession target"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_event_referencing_unknown_evidence(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["events"][0]["evidence_id"] = "ev-999999"

        with self.assertRaisesRegex(ValueError, "unknown or mismatched evidence"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_retraction_event_record_mismatch(self):
        ledger = EvidenceLifecycle()
        evidence_id = ledger.observe("树属于植物", "source-A")["evidence_id"]
        ledger.retract(evidence_id, "withdrawn")
        snapshot = ledger.snapshot()
        snapshot["events"][-1]["reason"] = "different reason"

        with self.assertRaisesRegex(ValueError, "does not match"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_closed_record_without_matching_event(self):
        ledger = EvidenceLifecycle()
        evidence_id = ledger.observe("树属于植物", "source-A")["evidence_id"]
        ledger.retract(evidence_id, "withdrawn")
        snapshot = ledger.snapshot()
        snapshot["events"].pop()

        with self.assertRaisesRegex(ValueError, "no matching lifecycle event"):
            EvidenceLifecycle.restore(snapshot)


    def test_restore_rejects_observation_statement_fact_mismatch(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["events"][0]["statement"] = "树属于动物"

        with self.assertRaisesRegex(ValueError, "observation statement"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_correction_statement_fact_mismatch(self):
        ledger = EvidenceLifecycle()
        old_id = ledger.observe("树属于动物", "source-A")["evidence_id"]
        ledger.correct(old_id, "树属于植物", "source-A", "corrected")
        snapshot = ledger.snapshot()
        snapshot["events"][-1]["statement"] = "树属于动物"

        with self.assertRaisesRegex(ValueError, "correction statement"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_retraction_before_observation(self):
        ledger = EvidenceLifecycle()
        evidence_id = ledger.observe("树属于植物", "source-A")["evidence_id"]
        ledger.retract(evidence_id, "withdrawn")
        snapshot = ledger.snapshot()
        snapshot["events"] = list(reversed(snapshot["events"]))
        for sequence, event in enumerate(snapshot["events"], start=1):
            event["sequence"] = sequence

        with self.assertRaisesRegex(ValueError, "retraction must follow"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_correction_before_original_observation(self):
        ledger = EvidenceLifecycle()
        old_id = ledger.observe("树属于动物", "source-A")["evidence_id"]
        ledger.correct(old_id, "树属于植物", "source-A", "corrected")
        snapshot = ledger.snapshot()
        snapshot["events"] = list(reversed(snapshot["events"]))
        for sequence, event in enumerate(snapshot["events"], start=1):
            event["sequence"] = sequence

        with self.assertRaisesRegex(ValueError, "correction must follow"):
            EvidenceLifecycle.restore(snapshot)


    def test_restore_rejects_tampered_rejected_observation_status(self):
        ledger = EvidenceLifecycle()
        ledger.observe("我猜树可能属于动物", "user")
        snapshot = ledger.snapshot()
        snapshot["events"][0]["status"] = "PARSED"

        with self.assertRaisesRegex(ValueError, "rejected observation event"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_tampered_rejected_observation_reason(self):
        ledger = EvidenceLifecycle()
        ledger.observe("我猜树可能属于动物", "user")
        snapshot = ledger.snapshot()
        snapshot["events"][0]["reason"] = "fabricated parser reason"

        with self.assertRaisesRegex(ValueError, "rejected observation event"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_extra_event_fields(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["events"][0]["hidden_truth"] = "树属于动物"

        with self.assertRaisesRegex(ValueError, "event schema"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_extra_rejected_event_fields(self):
        ledger = EvidenceLifecycle()
        ledger.observe("我猜树可能属于动物", "user")
        snapshot = ledger.snapshot()
        snapshot["events"][0]["trusted"] = True

        with self.assertRaisesRegex(ValueError, "event schema"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_extra_snapshot_fields(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["unverified_metadata"] = {"trusted": True}

        with self.assertRaisesRegex(ValueError, "snapshot schema"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_extra_record_fields(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["records"][0]["verified"] = True

        with self.assertRaisesRegex(ValueError, "record schema"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_extra_fact_fields(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["records"][0]["fact"]["confidence"] = 1.0

        with self.assertRaisesRegex(ValueError, "record schema"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_fact_type_tampering(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["records"][0]["fact"]["polarity"] = "true"

        with self.assertRaisesRegex(ValueError, "field types"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_fact_statement_mismatch(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["records"][0]["fact"]["object"] = "动物"

        with self.assertRaisesRegex(ValueError, "does not match its source statement"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_non_string_event_fields(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["events"][0]["source"] = {"claimed": "source-A"}

        with self.assertRaisesRegex(ValueError, "fields must be strings"):
            EvidenceLifecycle.restore(snapshot)

    def test_multi_step_correction_chain_preserves_all_superseded_records(self):
        ledger = EvidenceLifecycle()
        first = ledger.observe("树属于动物", "source-A")["evidence_id"]
        second = ledger.correct(first, "树属于植物", "source-B", "first correction")["new_evidence_id"]
        third = ledger.correct(second, "树属于生物", "source-C", "second correction")["new_evidence_id"]

        self.assertEqual([record.evidence_id for record in ledger.records],
                         ["ev-000001", "ev-000002", "ev-000003"])
        self.assertEqual([record.state for record in ledger.records],
                         ["SUPERSEDED", "SUPERSEDED", "ACTIVE"])
        self.assertEqual(ledger.records[0].superseded_by, second)
        self.assertEqual(ledger.records[1].superseded_by, third)
        self.assertEqual(ledger.query("树", "IS_A", "动物")["status"], "UNKNOWN")
        self.assertEqual(ledger.query("树", "IS_A", "植物")["status"], "UNKNOWN")
        self.assertEqual(ledger.query("树", "IS_A", "生物")["status"], "DIRECT")

        restored = EvidenceLifecycle.restore(ledger.snapshot())
        self.assertEqual(restored.snapshot(), ledger.snapshot())
        self.assertEqual(restored.query("树", "IS_A", "生物")["status"], "DIRECT")

    def test_retract_after_correction_preserves_chain_and_removes_active_claim(self):
        ledger = EvidenceLifecycle()
        first = ledger.observe("树属于动物", "source-A")["evidence_id"]
        second = ledger.correct(first, "树属于植物", "source-B", "correction")["new_evidence_id"]
        ledger.retract(second, "replacement withdrawn")

        self.assertEqual([record.state for record in ledger.records],
                         ["SUPERSEDED", "RETRACTED"])
        self.assertEqual(ledger.records[0].superseded_by, second)
        self.assertEqual(ledger.records[1].retraction_reason, "replacement withdrawn")
        self.assertEqual(ledger.query("树", "IS_A", "动物")["status"], "UNKNOWN")
        self.assertEqual(ledger.query("树", "IS_A", "植物")["status"], "UNKNOWN")

        restored = EvidenceLifecycle.restore(ledger.snapshot())
        self.assertEqual(restored.snapshot(), ledger.snapshot())
        self.assertEqual(restored.query("树", "IS_A", "动物")["status"], "UNKNOWN")
        self.assertEqual(restored.query("树", "IS_A", "植物")["status"], "UNKNOWN")

    def test_snapshot_restore_at_each_lifecycle_transition(self):
        ledger = EvidenceLifecycle()
        snapshots = []

        first = ledger.observe("树属于动物", "source-A")["evidence_id"]
        snapshots.append(ledger.snapshot())
        second = ledger.correct(first, "树属于植物", "source-B", "correction")["new_evidence_id"]
        snapshots.append(ledger.snapshot())
        ledger.retract(second, "withdrawn")
        snapshots.append(ledger.snapshot())

        expected_states = [
            ["ACTIVE"],
            ["SUPERSEDED", "ACTIVE"],
            ["SUPERSEDED", "RETRACTED"],
        ]
        for snapshot, states in zip(snapshots, expected_states):
            restored = EvidenceLifecycle.restore(snapshot)
            self.assertEqual([record.state for record in restored.records], states)
            self.assertEqual(restored.snapshot(), snapshot)

    def test_restore_rejects_observation_events_out_of_evidence_id_order(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于动物", "source-A")
        ledger.observe("树属于植物", "source-B")
        snapshot = ledger.snapshot()
        first = snapshot["events"][0]
        second = snapshot["events"][1]
        snapshot["events"][0] = {"sequence": 1, **{k: v for k, v in second.items() if k != "sequence"}}
        snapshot["events"][1] = {"sequence": 2, **{k: v for k, v in first.items() if k != "sequence"}}

        with self.assertRaisesRegex(ValueError, "creation order"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_duplicate_observation_event(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        duplicate = dict(snapshot["events"][0])
        duplicate["sequence"] = 2
        snapshot["events"].append(duplicate)

        with self.assertRaisesRegex(ValueError, "multiple introduction events"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_duplicate_retraction_event(self):
        ledger = EvidenceLifecycle()
        evidence_id = ledger.observe("树属于植物", "source-A")["evidence_id"]
        ledger.retract(evidence_id, "withdrawn")
        snapshot = ledger.snapshot()
        duplicate = dict(snapshot["events"][-1])
        duplicate["sequence"] = 3
        snapshot["events"].append(duplicate)

        with self.assertRaisesRegex(ValueError, "retraction must follow"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_rejects_omitted_observation_introduction(self):
        ledger = EvidenceLifecycle()
        ledger.observe("树属于植物", "source-A")
        snapshot = ledger.snapshot()
        snapshot["events"].clear()

        with self.assertRaisesRegex(ValueError, "no introduction event"):
            EvidenceLifecycle.restore(snapshot)

    def test_restore_cannot_detect_omitted_rejected_observation_event(self):
        ledger = EvidenceLifecycle()
        ledger.observe("我猜树可能属于动物", "user")
        snapshot = ledger.snapshot()
        self.assertEqual(snapshot["events"][0]["type"], "OBSERVATION_REJECTED")

        # Rejected observations create no evidence record. Without an external
        # checkpoint/hash anchor, restore cannot prove that this event was removed.
        snapshot["events"].clear()
        restored = EvidenceLifecycle.restore(snapshot)

        self.assertEqual(restored.records, [])
        self.assertEqual(restored.events, [])

    def test_restore_rejects_correction_before_original_observation(self):
        ledger = EvidenceLifecycle()
        first = ledger.observe("树属于动物", "source-A")["evidence_id"]
        ledger.correct(first, "树属于植物", "source-B", "correction")
        snapshot = ledger.snapshot()
        original = snapshot["events"][0]
        correction = snapshot["events"][1]
        snapshot["events"][0] = {"sequence": 1, **{k: v for k, v in correction.items() if k != "sequence"}}
        snapshot["events"][1] = {"sequence": 2, **{k: v for k, v in original.items() if k != "sequence"}}

        with self.assertRaises(ValueError):
            EvidenceLifecycle.restore(snapshot)



if __name__ == "__main__":
    unittest.main()
