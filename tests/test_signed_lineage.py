import dataclasses
import unittest
from nca.lineage import EvidenceRecord
from nca.signatures import PublicKeyRecord, create_envelope, generate_keypair
from nca.signed_lineage import sign_lineage_record, verify_signed_lineage

class SignedLineageTests(unittest.TestCase):
    def setUp(self):
        self.private_a, self.public_a = generate_keypair()
        self.private_b, self.public_b = generate_keypair()
        self.registry = {
            "key-A": PublicKeyRecord("source-A", "key-A", self.public_a),
            "key-B": PublicKeyRecord("source-B", "key-B", self.public_b),
        }
    def sign(self, record, key="A"):
        return sign_lineage_record(self.private_a if key == "A" else self.private_b,
            "key-A" if key == "A" else "key-B", record, "2026-12-01")
    def verify(self, envelopes, registry=None):
        return verify_signed_lineage(envelopes, self.registry if registry is None else registry, "2026-12-01")
    def test_valid_signed_copy_chain_preserves_parent_edges(self):
        a = EvidenceRecord("e-A", "source-A", "c", "OBSERVATION")
        b = EvidenceRecord("e-B", "source-B", "c", "COPY", ("e-A",))
        r = self.verify([self.sign(a), self.sign(b, "B")])
        self.assertEqual(r.status, "VALID_DECLARATIONS")
        self.assertEqual(r.records[1].parent_ids, ("e-A",))
        self.assertFalse(r.observations_proven)
        self.assertFalse(r.independence_proven)
    def test_removing_parent_after_signing_invalidates_signature(self):
        e = self.sign(EvidenceRecord("e-B", "source-B", "c", "COPY", ("e-A",)), "B")
        changed = dataclasses.replace(e, payload_json=e.payload_json.replace(
            '"parent_ids":["e-A"]', '"parent_ids":[]'))
        r = self.verify([changed])
        self.assertEqual(r.status, "UNTRUSTED_ATTESTATION")
        self.assertEqual(r.signature_statuses, ("INVALID_PAYLOAD",))
    def test_valid_self_signed_observation_is_not_proof(self):
        e = self.sign(EvidenceRecord("e-forged", "source-B", "c", "OBSERVATION"), "B")
        r = self.verify([e])
        self.assertEqual(r.status, "VALID_DECLARATIONS")
        self.assertFalse(r.observations_proven)
        self.assertFalse(r.independence_proven)
    def test_unknown_key_rejected(self):
        r = self.verify([self.sign(EvidenceRecord("e", "source-A", "c", "OBSERVATION"))], {})
        self.assertEqual(r.signature_statuses, ("UNKNOWN_KEY",))
    def test_source_key_mismatch_rejected(self):
        e = self.sign(EvidenceRecord("e", "source-A", "c", "OBSERVATION"))
        wrong = {"key-A": PublicKeyRecord("source-X", "key-A", self.public_a)}
        self.assertEqual(self.verify([e], wrong).signature_statuses, ("KEY_IDENTITY_MISMATCH",))
    def test_missing_parent_rejected(self):
        e = self.sign(EvidenceRecord("e-B", "source-B", "c", "COPY", ("missing",)), "B")
        self.assertEqual(self.verify([e]).status, "INVALID_LINEAGE_GRAPH")
    def test_cycle_rejected(self):
        a = EvidenceRecord("e-A", "source-A", "c", "DERIVATION", ("e-B",))
        b = EvidenceRecord("e-B", "source-B", "c", "DERIVATION", ("e-A",))
        self.assertEqual(self.verify([self.sign(a), self.sign(b, "B")]).status,
                         "INVALID_LINEAGE_GRAPH")
    def test_duplicate_evidence_id_rejected(self):
        a = EvidenceRecord("same", "source-A", "c", "OBSERVATION")
        b = EvidenceRecord("same", "source-B", "c", "OBSERVATION")
        self.assertEqual(self.verify([self.sign(a), self.sign(b, "B")]).status,
                         "INVALID_LINEAGE_GRAPH")
    def test_copy_claim_mismatch_rejected(self):
        a = EvidenceRecord("e-A", "source-A", "claim-A", "OBSERVATION")
        b = EvidenceRecord("e-B", "source-B", "claim-B", "COPY", ("e-A",))
        self.assertEqual(self.verify([self.sign(a), self.sign(b, "B")]).status,
                         "INVALID_LINEAGE_GRAPH")
    def test_signed_payload_with_non_string_identity_is_rejected(self):
        payload = {"attestation_type": "NCA_LINEAGE_V1", "evidence_id": [],
                   "source_id": "source-A", "claim_id": "c",
                   "kind": "OBSERVATION", "parent_ids": []}
        e = create_envelope(self.private_a, "source-A", "key-A", 1,
                            "2026-12-01", payload)
        self.assertEqual(self.verify([e]).status, "INVALID_ATTESTATION_PAYLOAD")
    def test_signed_source_field_cannot_disagree_with_signer(self):
        payload = {"attestation_type": "NCA_LINEAGE_V1", "evidence_id": "e",
                   "source_id": "source-B", "claim_id": "c",
                   "kind": "OBSERVATION", "parent_ids": []}
        e = create_envelope(self.private_a, "source-A", "key-A", 1,
                            "2026-12-01", payload)
        self.assertEqual(self.verify([e]).status, "SOURCE_BINDING_MISMATCH")
    def test_compromised_key_withholds_current_trust(self):
        e = self.sign(EvidenceRecord("e", "source-A", "c", "OBSERVATION"))
        registry = {"key-A": dataclasses.replace(self.registry["key-A"],
                     compromised_from="2026-06-01")}
        r = self.verify([e], registry)
        self.assertEqual(r.status, "UNTRUSTED_ATTESTATION")
        self.assertEqual(r.signature_statuses, ("KEY_COMPROMISED",))

if __name__ == "__main__": unittest.main()
