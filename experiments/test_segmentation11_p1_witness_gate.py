import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from generate_segmentation11_p1_fixtures import build as fixtures
from segmentation11_p1_package import build
from segmentation11_p1_intake import accept
from segmentation11_p1_run_lifecycle import initialize_run, freeze_run, unseal_for_evaluator, canonical_bytes, sha256
from segmentation11_p1_audit_export import export
from segmentation11_p1_witness_receipt import create_receipt
from segmentation11_p1_witness_gate import record_witness_receipt


class WitnessGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = self.root / "intake"
        self.store.mkdir()
        self.package, _ = build(fixtures())
        self.run_root = self.root / "runs"
        self.run = initialize_run("gate-run", self.package["package_sha256"], self.run_root)
        submission = {"schema_version": "NCA-SEG11-P1-SUBMISSION-02", "submission_id": "candidate-gate",
                      "task_package_sha256": self.package["package_sha256"], "responses": []}
        accept(self.package, json.dumps(submission).encode("utf-8"), self.store, self.run)
        self.frozen = freeze_run("gate-run", self.package["package_sha256"], self.store, self.run_root)
        self.archive = self.root / "audit.zip"
        export(self.run, self.store, self.archive)
        self.private, self.public = self.root / "private.pem", self.root / "public.pem"
        subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(self.private)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(["openssl", "pkey", "-in", str(self.private), "-pubout", "-out", str(self.public)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.receipt, self.signature = self.root / "receipt.json", self.root / "receipt.sig"
        create_receipt(self.archive, "witness-gate-test", "offline-vault:gate-run", self.private, self.receipt, self.signature)

    def tearDown(self):
        self.tmp.cleanup()

    def test_unsafe_run_id_rejected_before_path_resolution(self):
        with self.assertRaisesRegex(ValueError, "safe non-empty identifier"):
            record_witness_receipt("../outside", self.archive, self.receipt, self.signature, self.public, self.run_root)

    def test_strict_unseal_rejects_run_without_witness_event(self):
        with self.assertRaisesRegex(ValueError, "requires a verified witness"):
            unseal_for_evaluator("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public)

    def test_verified_witness_event_is_mandatory_precondition(self):
        recorded = record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        self.assertEqual(recorded["event"]["event_type"], "WITNESS_RECEIPT_VERIFIED")
        event = unseal_for_evaluator("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                     "evaluator", self.archive, self.receipt, self.signature, self.public)
        self.assertEqual(event["event_type"], "EVALUATOR_UNSEALED")

    def test_wrong_signature_cannot_record_witness_event(self):
        self.signature.write_bytes(self.signature.read_bytes() + b"x")
        with self.assertRaisesRegex(ValueError, "signature length"):
            record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual([e["event_type"] for e in _load_events(self.run)], ["RUN_OPENED", "RUN_FROZEN"])


    def test_archive_mutation_after_witness_record_blocks_unseal(self):
        record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        self.archive.write_bytes(self.archive.read_bytes() + b"tampered")
        with self.assertRaisesRegex(ValueError, "archive_sha256"):
            unseal_for_evaluator("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public)

    def test_signature_mutation_after_witness_record_blocks_unseal(self):
        record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        self.signature.write_bytes(self.signature.read_bytes() + b"x")
        with self.assertRaisesRegex(ValueError, "signature length"):
            unseal_for_evaluator("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public)

    def test_receipt_mutation_after_witness_record_blocks_unseal(self):
        record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        self.receipt.write_bytes(self.receipt.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "canonical"):
            unseal_for_evaluator("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public)

    def test_valid_receipt_from_another_run_is_rejected(self):
        other_run = initialize_run("other-gate-run", self.package["package_sha256"], self.run_root)
        other_store = self.root / "other-intake"
        other_store.mkdir()
        submission = {"schema_version": "NCA-SEG11-P1-SUBMISSION-02", "submission_id": "candidate-other",
                      "task_package_sha256": self.package["package_sha256"], "responses": []}
        accept(self.package, json.dumps(submission).encode("utf-8"), other_store, other_run)
        freeze_run("other-gate-run", self.package["package_sha256"], other_store, self.run_root)
        other_archive = self.root / "other-audit.zip"
        export(other_run, other_store, other_archive)
        other_receipt, other_signature = self.root / "other-receipt.json", self.root / "other-receipt.sig"
        create_receipt(other_archive, "other-witness", "offline-vault:other-run",
                       self.private, other_receipt, other_signature)
        with self.assertRaisesRegex(ValueError, "run ID mismatch"):
            record_witness_receipt("gate-run", other_archive, other_receipt, other_signature,
                                   self.public, self.run_root)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual([e["event_type"] for e in _load_events(self.run)], ["RUN_OPENED", "RUN_FROZEN"])


    def test_rehashed_event_identity_tamper_is_detected_against_signed_receipt(self):
        record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        events_path = self.run / "events.jsonl"
        lines = events_path.read_bytes().splitlines()
        event = json.loads(lines[-1].decode("utf-8"))
        event["payload"]["witness_identity_asserted_in_signed_receipt"] = "forged-local-identity"
        core = {k: v for k, v in event.items() if k != "event_sha256"}
        event["event_sha256"] = sha256(canonical_bytes(core))
        lines[-1] = canonical_bytes(event)
        events_path.write_bytes(b"\\n".join(lines) + b"\\n")
        with self.assertRaisesRegex(ValueError, "differs from signed receipt"):
            unseal_for_evaluator("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public)

    def test_witness_event_is_single_use_and_replay_rejected(self):
        record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        with self.assertRaisesRegex(ValueError, "not-yet-unsealed"):
            record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)


if __name__ == "__main__":
    unittest.main()
