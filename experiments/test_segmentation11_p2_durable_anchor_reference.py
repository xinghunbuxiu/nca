#!/usr/bin/env python3
from __future__ import annotations

import multiprocessing
import subprocess
import tempfile
import unittest
from pathlib import Path

from segmentation11_p1_external_monotonic_anchor import (
    AnchorError, ExternalReleaseDecisionClient, _canonical,
)
from segmentation11_p1_witness_trust_policy import (
    SCHEMA as POLICY_SCHEMA, _canonical as _policy_canonical, _sha, public_key_fingerprint,
)
from segmentation11_p2_durable_anchor_reference import DurableReferenceAnchor


def _release_worker(args, barrier, output):
    state, private, public, pin, policy_public, policy_pin, checkpoint, operation_id = args
    service = DurableReferenceAnchor(
        Path(state), Path(private), anchor_id="p2-test",
        policy_root_public_key=Path(policy_public),
        expected_policy_root_sha256=policy_pin,
    )
    client = ExternalReleaseDecisionClient(
        service, Path(public), expected_signing_key_sha256=pin,
        expected_anchor_id="p2-test",
    )
    barrier.wait()
    try:
        receipt = client.append_release_decision(
            expected_revision=2, expected_sequence=2,
            expected_checkpoint_sha256=checkpoint,
            run_id="race-run", frozen_manifest_sha256="a" * 64,
            witness_identity="witness-A", witness_key_sha256="b" * 64,
            operation_id=operation_id,
        )
        output.put(receipt.status)
    except AnchorError:
        output.put("CONFLICT")


class DurableAnchorReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.private = self.root / "anchor-private.pem"
        self.public = self.root / "anchor-public.pem"
        self.policy_private = self.root / "policy-root-private.pem"
        self.policy_public = self.root / "policy-root-public.pem"
        for private, public in ((self.private, self.public),
                                (self.policy_private, self.policy_public)):
            subprocess.run(
                ["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt",
                 "rsa_keygen_bits:2048", "-out", str(private)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            subprocess.run(
                ["openssl", "pkey", "-in", str(private), "-pubout", "-out", str(public)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
        self.pin = public_key_fingerprint(self.public)
        self.policy_pin = public_key_fingerprint(self.policy_public)
        self.state = self.root / "anchor-state.json"
        self.service = self._service()
        self._install_policy(sequence=1, active=True)
        self.client = self._client(self.service)

    def tearDown(self):
        self.temp.cleanup()

    def _service(self):
        return DurableReferenceAnchor(
            self.state, self.private, anchor_id="p2-test",
            policy_root_public_key=self.policy_public,
            expected_policy_root_sha256=self.policy_pin,
        )

    def _client(self, service):
        return ExternalReleaseDecisionClient(
            service, self.public, expected_signing_key_sha256=self.pin,
            expected_anchor_id="p2-test")

    def _signed_policy(self, sequence, active):
        policy = {
            "schema": POLICY_SCHEMA, "generation": 1, "sequence": sequence,
            "witnesses": ([{"identity": "witness-A",
                            "public_key_sha256": "b" * 64,
                            "status": "ACTIVE" if active else "REVOKED"}]),
        }
        raw = _policy_canonical(policy) + b"\n"
        unsigned = self.root / "policy.json"
        signature = self.root / "policy.sig"
        unsigned.write_bytes(raw)
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", str(self.policy_private),
             "-out", str(signature), str(unsigned)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        return raw, signature.read_bytes()

    def _install_policy(self, sequence, active):
        raw, signature = self._signed_policy(sequence, active)
        self.service.install_signed_policy(raw, signature)

    def _request(self, operation_id="1" * 32):
        state = self.service.snapshot_for_test()
        return dict(
            expected_revision=state["revision"],
            expected_sequence=state["sequence"],
            expected_checkpoint_sha256=state["checkpoint_sha256"],
            run_id="durable-run", frozen_manifest_sha256="a" * 64,
            witness_identity="witness-A", witness_key_sha256="b" * 64,
            operation_id=operation_id,
        )

    def test_committed_receipt_survives_service_reconstruction(self):
        request = self._request()
        first = self.client.append_release_decision(**request)
        restarted = self._service()
        retry = self._client(restarted).append_release_decision(**request)
        self.assertEqual(first, retry)
        snapshot = restarted.snapshot_for_test()
        self.assertEqual(snapshot["revision"], 3)
        self.assertEqual(len(snapshot["decisions"]), 1)
        self.assertEqual(len(snapshot["operations"]), 1)

    def test_same_operation_id_with_different_request_is_rejected_after_restart(self):
        request = self._request("2" * 32)
        self.client.append_release_decision(**request)
        restarted = self._service()
        request["run_id"] = "different-run"
        with self.assertRaisesRegex(AnchorError, "reused"):
            self._client(restarted).append_release_decision(**request)

    def test_revocation_first_denies_release_and_persists_conflict(self):
        request = self._request("3" * 32)
        self._install_policy(sequence=2, active=False)
        restarted = self._service()
        with self.assertRaisesRegex(AnchorError, "conflicted"):
            self._client(restarted).append_release_decision(**request)
        again = self._service()
        with self.assertRaisesRegex(AnchorError, "conflicted"):
            self._client(again).append_release_decision(**request)
        self.assertEqual(again.snapshot_for_test()["decisions"], [])

    def test_release_first_is_durable_before_later_signed_revocation(self):
        receipt = self.client.append_release_decision(**self._request("4" * 32))
        self.assertEqual(receipt.status, "COMMITTED")
        self._install_policy(sequence=2, active=False)
        snapshot = self.service.snapshot_for_test()
        self.assertEqual(snapshot["decisions"][0]["revision"], 3)
        self.assertEqual(snapshot["revision"], 4)
        self.assertNotIn("witness-A", snapshot["active_witnesses"])

    def test_invalid_policy_signature_does_not_change_anchor_head(self):
        before = self.service.snapshot_for_test()
        raw, signature = self._signed_policy(sequence=2, active=False)
        with self.assertRaises(AnchorError):
            self.service.install_signed_policy(raw, signature + b"x")
        after = self.service.snapshot_for_test()
        self.assertEqual(after, before)

    def test_policy_sequence_rollback_or_skip_is_rejected(self):
        before = self.service.snapshot_for_test()
        raw, signature = self._signed_policy(sequence=3, active=False)
        with self.assertRaisesRegex(AnchorError, "rollback or non-contiguous"):
            self.service.install_signed_policy(raw, signature)
        self.assertEqual(self.service.snapshot_for_test(), before)

    def test_persisted_policy_signature_is_reverified_after_restart(self):
        import base64
        import json
        state = self.service.snapshot_for_test()
        bundle = state["policy_bundle"]
        raw = bytearray(base64.b64decode(bundle["raw"]))
        raw[-2] = ord(" ")
        altered = bytes(raw)
        bundle["raw"] = base64.b64encode(altered).decode("ascii")
        bundle["policy_sha256"] = _sha(altered)
        self.service._store(state)
        with self.assertRaisesRegex(AnchorError, "failed verification"):
            self._service()

    def test_policy_generation_cannot_jump(self):
        raw, signature = self._signed_policy(sequence=2, active=False)
        import json
        policy = json.loads(raw.decode("utf-8"))
        policy["generation"] = 3
        raw = _policy_canonical(policy) + b"\\n"
        unsigned = self.root / "policy-generation-jump.json"
        signature_path = self.root / "policy-generation-jump.sig"
        unsigned.write_bytes(raw)
        subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", str(self.policy_private),
             "-out", str(signature_path), str(unsigned)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        with self.assertRaisesRegex(AnchorError, "generation rollback or non-contiguous"):
            self.service.install_signed_policy(raw, signature_path.read_bytes())

    def test_service_validates_untrusted_release_request_schema(self):
        before = self.service.snapshot_for_test()
        malformed = self._request("7" * 32)
        malformed["decision_type"] = "EVALUATOR_KEY_RELEASE"
        malformed["unreviewed_override"] = True
        with self.assertRaisesRegex(AnchorError, "exact service contract"):
            self.service.append_release_decision(**malformed)
        malformed = self._request("8" * 32)
        malformed["decision_type"] = "EVALUATOR_KEY_RELEASE"
        malformed["expected_revision"] = True
        with self.assertRaisesRegex(AnchorError, "positive integer"):
            self.service.append_release_decision(**malformed)
        malformed = self._request("9" * 32)
        malformed["decision_type"] = "ADMIN_OVERRIDE"
        with self.assertRaisesRegex(AnchorError, "unsupported release decision"):
            self.service.append_release_decision(**malformed)
        self.assertEqual(self.service.snapshot_for_test(), before)

    def test_service_refuses_direct_unsigned_witness_mutation(self):
        with self.assertRaisesRegex(AnchorError, "root-signed policy"):
            self.service.set_witness("attacker", "c" * 64)
        with self.assertRaisesRegex(AnchorError, "root-signed policy"):
            self.service.revoke_witness("witness-A")

    def test_wrong_policy_root_pin_prevents_service_start(self):
        with self.assertRaisesRegex(AnchorError, "does not match service pin"):
            DurableReferenceAnchor(
                self.state, self.private, anchor_id="p2-test",
                policy_root_public_key=self.policy_public,
                expected_policy_root_sha256="0" * 64,
            )

    def test_noncanonical_or_tampered_state_fails_closed(self):
        original = self.state.read_bytes()
        self.state.write_bytes(original + b" ")
        with self.assertRaisesRegex(AnchorError, "not canonical"):
            self._service()
        self.state.write_bytes(b"{")
        with self.assertRaisesRegex(AnchorError, "unreadable"):
            self._service()

    def test_two_processes_with_different_ids_have_one_cas_winner(self):
        context = multiprocessing.get_context("fork")
        barrier = context.Barrier(2)
        output = context.Queue()
        checkpoint = self.service.snapshot_for_test()["checkpoint_sha256"]
        args = [
            (str(self.state), str(self.private), str(self.public), self.pin,
             str(self.policy_public), self.policy_pin, checkpoint, "5" * 32),
            (str(self.state), str(self.private), str(self.public), self.pin,
             str(self.policy_public), self.policy_pin, checkpoint, "6" * 32),
        ]
        workers = [context.Process(target=_release_worker, args=(item, barrier, output))
                   for item in args]
        for worker in workers:
            worker.start()
        outcomes = [output.get(timeout=30) for _ in workers]
        for worker in workers:
            worker.join(30)
            self.assertEqual(worker.exitcode, 0)
        self.assertEqual(sorted(outcomes), ["COMMITTED", "CONFLICT"])
        snapshot = self.service.snapshot_for_test()
        self.assertEqual(len(snapshot["decisions"]), 1)
        self.assertEqual(snapshot["revision"], 3)


if __name__ == "__main__":
    unittest.main()
