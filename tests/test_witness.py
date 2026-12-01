import dataclasses
import unittest
from nca.lineage import EvidenceRecord
from nca.signatures import PublicKeyRecord, generate_keypair
from nca.signed_lineage import sign_lineage_record, verify_signed_lineage
from nca.witness import CollectionEvent, sign_collection_event, verify_collection_events

class WitnessTests(unittest.TestCase):
    def setUp(self):
        self.private, self.registry = {}, {}
        for source in ("collector", "witness", "other"):
            self.private[source], pub = generate_keypair()
            self.registry["key-"+source] = PublicKeyRecord(source, "key-"+source, pub)
        rec = EvidenceRecord("obs-1", "collector", "claim-1", "OBSERVATION")
        env = sign_lineage_record(self.private["collector"], "key-collector", rec, "2026-12-01")
        self.lineage = verify_signed_lineage([env], self.registry, "2026-12-01")
        self.event = CollectionEvent("event-1", "obs-1", "claim-1", "collector",
                                     "witness", "2026-12-01", "nonce-1", "manual-inspection")
    def pair(self, event=None):
        e = event or self.event
        return [sign_collection_event(self.private["collector"], "key-collector", e,
                                      "COLLECTOR", "2026-12-01"),
                sign_collection_event(self.private["witness"], "key-witness", e,
                                      "WITNESS", "2026-12-01")]
    def verify(self, envs):
        return verify_collection_events(envs, self.registry, "2026-12-01", self.lineage)
    def test_valid_dual_signature(self):
        r = self.verify(self.pair())
        self.assertEqual(r.status, "WITNESSED_COLLECTION_EVENTS")
        self.assertEqual(r.witnessed_event_count, 1)
        self.assertFalse(r.observations_proven or r.claim_truth_proven or r.independence_proven)
    def test_missing_witness(self):
        self.assertEqual(self.verify(self.pair()[:1]).status, "INCOMPLETE_WITNESS_PAIR")
    def test_duplicate_role(self):
        a = self.pair()[0]
        self.assertEqual(self.verify([a, a]).status, "DUPLICATE_OR_MISSING_ROLE")
    def test_self_witness_rejected_at_construction(self):
        with self.assertRaises(ValueError):
            CollectionEvent("e","obs-1","claim-1","collector","collector","2026-12-01","n","m")
    def test_tampering_invalidates_signature(self):
        a,b = self.pair()
        b = dataclasses.replace(b, payload_json=b.payload_json.replace(
            '"observed_at":"2026-12-01"', '"observed_at":"2026-11-30"'))
        self.assertEqual(self.verify([a,b]).status, "UNTRUSTED_EVENT_SIGNATURE")
    def test_signers_must_sign_same_statement(self):
        a = self.pair()[0]
        other = dataclasses.replace(self.event, observed_at="2026-11-30")
        b = sign_collection_event(self.private["witness"], "key-witness", other,
                                  "WITNESS", "2026-12-01")
        self.assertEqual(self.verify([a,b]).status, "EVENT_STATEMENT_MISMATCH")
    def test_nonce_replay_detected_in_batch(self):
        first = self.pair()
        second = self.pair(dataclasses.replace(self.event, event_id="event-2"))
        self.assertEqual(self.verify(first+second).status, "REPLAY_DETECTED")
    def test_evidence_binding_required(self):
        self.assertEqual(self.verify(self.pair(dataclasses.replace(
            self.event, evidence_id="unknown"))).status, "EVIDENCE_BINDING_MISMATCH")
    def test_invalid_lineage_rejected(self):
        empty = verify_signed_lineage([], self.registry, "2026-12-01")
        r = verify_collection_events(self.pair(), self.registry, "2026-12-01", empty)
        self.assertEqual(r.status, "INVALID_SIGNED_LINEAGE")
    def test_bad_date_rejected(self):
        with self.assertRaises(ValueError):
            CollectionEvent("e","obs-1","claim-1","collector","witness","bad","n","m")

if __name__ == "__main__":
    unittest.main()
