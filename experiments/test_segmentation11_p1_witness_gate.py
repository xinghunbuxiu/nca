import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from generate_segmentation11_p1_fixtures import build as fixtures
from segmentation11_p1_package import build
from segmentation11_p1_intake import accept
from segmentation11_p1_run_lifecycle import initialize_run, freeze_run, unseal_for_evaluator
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

    def test_strict_unseal_rejects_run_without_witness_event(self):
        with self.assertRaisesRegex(ValueError, "requires a verified witness"):
            unseal_for_evaluator("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store, "evaluator")

    def test_verified_witness_event_is_mandatory_precondition(self):
        recorded = record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        self.assertEqual(recorded["event"]["event_type"], "WITNESS_RECEIPT_VERIFIED")
        event = unseal_for_evaluator("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store, "evaluator")
        self.assertEqual(event["event_type"], "EVALUATOR_UNSEALED")

    def test_wrong_signature_cannot_record_witness_event(self):
        self.signature.write_bytes(self.signature.read_bytes() + b"x")
        with self.assertRaisesRegex(ValueError, "signature length"):
            record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual([e["event_type"] for e in _load_events(self.run)], ["RUN_OPENED", "RUN_FROZEN"])

    def test_witness_event_is_single_use_and_replay_rejected(self):
        record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)
        with self.assertRaisesRegex(ValueError, "not-yet-unsealed"):
            record_witness_receipt("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root)


if __name__ == "__main__":
    unittest.main()
