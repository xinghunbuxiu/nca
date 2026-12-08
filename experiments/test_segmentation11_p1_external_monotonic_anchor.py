#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

from segmentation11_p1_external_monotonic_anchor import (
    AnchorConflict, AnchorError, ExternalMonotonicAnchorClient, ExternalReleaseDecisionClient,
    RELEASE_DECISION_SCHEMA, SCHEMA, _canonical,
    _sha,
)


class FakeAnchorService:
    """Test-only atomic service model; not a production trust anchor."""

    def __init__(self, private_key: Path, anchor_id="test-anchor"):
        self.private_key = private_key
        self.anchor_id = anchor_id
        self.revision = 1
        self.sequence = 1
        self.checkpoint = "1" * 64
        self.lock = threading.Lock()
        self.operations = {}
        self.decision_log = []

    def _signed(self, status, operation_id=None):
        payload = {
            "schema": SCHEMA, "anchor_id": self.anchor_id,
            "revision": self.revision, "sequence": self.sequence,
            "checkpoint_sha256": self.checkpoint, "status": status,
            "operation_id": operation_id,
        }
        raw = _canonical(payload)
        with tempfile.TemporaryDirectory() as td:
            body, sig = Path(td) / "body", Path(td) / "sig"
            body.write_bytes(raw)
            subprocess.run(["openssl", "dgst", "-sha256", "-sign",
                            str(self.private_key), "-out", str(sig), str(body)],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            return raw, sig.read_bytes()

    def read_anchor(self):
        with self.lock:
            return self._signed("HEAD")

    def compare_and_swap(self, **request):
        with self.lock:
            operation_id = request["operation_id"]
            prior = self.operations.get(operation_id)
            if prior is not None:
                old_request, receipt = prior
                if old_request != request:
                    raise AnchorError("idempotency key reused with different request")
                return receipt
            expected = (request["expected_revision"], request["expected_sequence"],
                        request["expected_checkpoint_sha256"])
            actual = (self.revision, self.sequence, self.checkpoint)
            if expected != actual or request["new_sequence"] != self.sequence + 1:
                return self._signed("CONFLICT", operation_id)
            self.revision += 1
            self.sequence = request["new_sequence"]
            self.checkpoint = request["new_checkpoint_sha256"]
            receipt = self._signed("COMMITTED", operation_id)
            self.operations[operation_id] = (dict(request), receipt)
            return receipt


    def _signed_release(self, payload):
        raw = _canonical(payload)
        with tempfile.TemporaryDirectory() as td:
            body, sig = Path(td) / "body", Path(td) / "sig"
            body.write_bytes(raw)
            subprocess.run(["openssl", "dgst", "-sha256", "-sign",
                            str(self.private_key), "-out", str(sig), str(body)],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            return raw, sig.read_bytes()

    def revoke_witness(self, *, new_checkpoint):
        with self.lock:
            self.revision += 1
            self.sequence += 1
            self.checkpoint = new_checkpoint
            self.active_witnesses = {}

    def append_release_decision(self, **request):
        with self.lock:
            operation_id = request["operation_id"]
            prior = self.operations.get(operation_id)
            if prior is not None:
                old_request, receipt = prior
                if old_request != request:
                    raise AnchorError("idempotency key reused with different request")
                return receipt
            expected = (request["expected_revision"], request["expected_sequence"],
                        request["expected_checkpoint_sha256"])
            actual = (self.revision, self.sequence, self.checkpoint)
            active = getattr(self, "active_witnesses", {}).get(request["witness_identity"])
            allowed = active == request["witness_key_sha256"]
            status = "COMMITTED" if expected == actual and allowed else "CONFLICT"
            next_revision = self.revision + 1 if status == "COMMITTED" else self.revision
            decision_body = {
                "anchor_id": self.anchor_id, "revision": next_revision,
                "sequence": self.sequence, "checkpoint_sha256": self.checkpoint,
                "operation_id": operation_id, "run_id": request["run_id"],
                "frozen_manifest_sha256": request["frozen_manifest_sha256"],
                "witness_identity": request["witness_identity"],
                "witness_key_sha256": request["witness_key_sha256"],
                "decision_type": request["decision_type"],
            }
            decision_digest = _sha(_canonical(decision_body)) if status == "COMMITTED" else None
            payload = {
                "schema": RELEASE_DECISION_SCHEMA, **decision_body,
                "status": status, "decision_sha256": decision_digest,
            }
            receipt = self._signed_release(payload)
            if status == "COMMITTED":
                self.revision = next_revision
                self.decision_log = getattr(self, "decision_log", []) + [payload]
            self.operations[operation_id] = (dict(request), receipt)
            return receipt


class ExternalMonotonicAnchorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.private = self.root / "anchor-private.pem"
        self.public = self.root / "anchor-public.pem"
        subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt",
                        "rsa_keygen_bits:2048", "-out", str(self.private)],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(["openssl", "pkey", "-in", str(self.private), "-pubout",
                        "-out", str(self.public)], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.service = FakeAnchorService(self.private)
        from segmentation11_p1_witness_trust_policy import public_key_fingerprint
        self.pin = public_key_fingerprint(self.public)
        self.client = ExternalMonotonicAnchorClient(
            self.service, self.public, expected_signing_key_sha256=self.pin,
            expected_anchor_id="test-anchor")

    def tearDown(self):
        self.temp.cleanup()

    def test_signed_head_requires_independent_revision_and_checkpoint_pin(self):
        state = self.client.read(expected_revision=1, expected_sequence=1,
                                 expected_checkpoint_sha256="1" * 64)
        self.assertEqual(state.status, "HEAD")
        with self.assertRaisesRegex(AnchorError, "differs from independent"):
            self.client.read(expected_revision=1, expected_sequence=1,
                             expected_checkpoint_sha256="2" * 64)
        with self.assertRaises(AnchorError):
            self.client.read(expected_revision=0, expected_sequence=1,
                             expected_checkpoint_sha256="1" * 64)

    def test_signed_compare_and_swap_advances_exactly_once(self):
        result = self.client.compare_and_swap(
            expected_revision=1, expected_sequence=1,
            expected_checkpoint_sha256="1" * 64,
            new_sequence=2, new_checkpoint_sha256="2" * 64,
            operation_id="a" * 32)
        self.assertEqual((result.revision, result.sequence, result.status),
                         (2, 2, "COMMITTED"))
        current = self.client.read(expected_revision=2, expected_sequence=2,
                                   expected_checkpoint_sha256="2" * 64)
        self.assertEqual(current.checkpoint_sha256, "2" * 64)

    def test_compare_and_swap_conflict_is_signed_and_fail_closed(self):
        with self.assertRaises(AnchorConflict) as caught:
            self.client.compare_and_swap(
                expected_revision=1, expected_sequence=1,
                expected_checkpoint_sha256="9" * 64,
                new_sequence=2, new_checkpoint_sha256="2" * 64,
                operation_id="b" * 32)
        self.assertEqual(caught.exception.state.status, "CONFLICT")
        self.assertEqual(caught.exception.state.checkpoint_sha256, "1" * 64)

    def test_idempotent_retry_returns_original_signed_receipt(self):
        kwargs = dict(expected_revision=1, expected_sequence=1,
                      expected_checkpoint_sha256="1" * 64,
                      new_sequence=2, new_checkpoint_sha256="2" * 64,
                      operation_id="c" * 32)
        first = self.client.compare_and_swap(**kwargs)
        retry = self.client.compare_and_swap(**kwargs)
        self.assertEqual(first, retry)
        self.assertEqual(self.service.revision, 2)
        self.assertEqual(len(self.service.operations), 1)

    def test_reused_operation_id_with_different_request_is_rejected_by_service(self):
        kwargs = dict(expected_revision=1, expected_sequence=1,
                      expected_checkpoint_sha256="1" * 64,
                      new_sequence=2, new_checkpoint_sha256="2" * 64,
                      operation_id="d" * 32)
        self.client.compare_and_swap(**kwargs)
        kwargs["new_checkpoint_sha256"] = "3" * 64
        with self.assertRaisesRegex(AnchorError, "reused"):
            self.client.compare_and_swap(**kwargs)

    def test_wrong_signing_key_pin_is_rejected(self):
        with self.assertRaisesRegex(AnchorError, "fingerprint"):
            ExternalMonotonicAnchorClient(
                self.service, self.public, expected_signing_key_sha256="f" * 64,
                expected_anchor_id="test-anchor")

    def test_transport_response_tampering_is_rejected(self):
        class Tampered:
            def read_anchor(inner):
                raw, signature = self.service.read_anchor()
                value = json.loads(raw)
                value["checkpoint_sha256"] = "f" * 64
                return _canonical(value), signature
            def compare_and_swap(inner, **kwargs):
                return self.service.compare_and_swap(**kwargs)
        client = ExternalMonotonicAnchorClient(
            Tampered(), self.public, expected_signing_key_sha256=self.pin,
            expected_anchor_id="test-anchor")
        with self.assertRaises(AnchorError):
            client.read(expected_revision=1, expected_sequence=1,
                        expected_checkpoint_sha256="1" * 64)

    def test_two_concurrent_cas_requests_have_one_winner(self):
        barrier = threading.Barrier(2)
        results = []
        lock = threading.Lock()

        def contender(operation_id, digest):
            barrier.wait()
            try:
                result = self.client.compare_and_swap(
                    expected_revision=1, expected_sequence=1,
                    expected_checkpoint_sha256="1" * 64,
                    new_sequence=2, new_checkpoint_sha256=digest,
                    operation_id=operation_id)
                outcome = ("committed", result)
            except AnchorConflict as exc:
                outcome = ("conflict", exc.state)
            with lock:
                results.append(outcome)

        threads = [
            threading.Thread(target=contender, args=("1" * 32, "2" * 64)),
            threading.Thread(target=contender, args=("2" * 32, "3" * 64)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(kind == "committed" for kind, _ in results), 1)
        self.assertEqual(sum(kind == "conflict" for kind, _ in results), 1)
        self.assertEqual(self.service.revision, 2)

    def test_non_object_signed_envelope_is_rejected_cleanly(self):
        class Malformed:
            def read_anchor(inner):
                raw = b"[]\n"
                with tempfile.TemporaryDirectory() as td:
                    body, sig = Path(td) / "body", Path(td) / "sig"
                    body.write_bytes(raw)
                    subprocess.run(["openssl", "dgst", "-sha256", "-sign",
                                    str(self.private), "-out", str(sig), str(body)],
                                   check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    return raw, sig.read_bytes()
            def compare_and_swap(inner, **kwargs):
                return self.service.compare_and_swap(**kwargs)
        client = ExternalMonotonicAnchorClient(
            Malformed(), self.public, expected_signing_key_sha256=self.pin,
            expected_anchor_id="test-anchor")
        with self.assertRaisesRegex(AnchorError, "JSON object"):
            client.read(expected_revision=1, expected_sequence=1,
                        expected_checkpoint_sha256="1" * 64)
    def test_invalid_sequence_transition_is_rejected_before_transport(self):
        with self.assertRaisesRegex(AnchorError, "exactly once"):
            self.client.compare_and_swap(
                expected_revision=1, expected_sequence=1,
                expected_checkpoint_sha256="1" * 64,
                new_sequence=3, new_checkpoint_sha256="3" * 64,
                operation_id="e" * 32)


    def _release_client(self, transport=None):
        return ExternalReleaseDecisionClient(
            transport or self.service, self.public,
            expected_signing_key_sha256=self.pin, expected_anchor_id="test-anchor")

    def _release_request(self, operation_id="9" * 32):
        return dict(
            expected_revision=self.service.revision,
            expected_sequence=self.service.sequence,
            expected_checkpoint_sha256=self.service.checkpoint,
            run_id="seg11-run-001", frozen_manifest_sha256="a" * 64,
            witness_identity="witness-alpha", witness_key_sha256="b" * 64,
            operation_id=operation_id,
        )

    def test_revocation_before_release_decision_denies_old_head(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        request = self._release_request()
        self.service.revoke_witness(new_checkpoint="c" * 64)
        with self.assertRaisesRegex(AnchorError, "conflicted"):
            self._release_client().append_release_decision(**request)
        self.assertEqual(getattr(self.service, "decision_log", []), [])

    def test_release_decision_before_revocation_is_serialized_first(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        request = self._release_request("8" * 32)
        receipt = self._release_client().append_release_decision(**request)
        self.assertEqual(receipt.status, "COMMITTED")
        self.assertEqual(receipt.revision, 2)
        self.service.revoke_witness(new_checkpoint="c" * 64)
        self.assertEqual(self.service.revision, 3)
        self.assertEqual(self.service.decision_log[0]["revision"], 2)

    def test_stale_revision_and_revoked_witness_are_conflicts(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        request = self._release_request("7" * 32)
        self.service.revision += 1
        with self.assertRaisesRegex(AnchorError, "conflicted"):
            self._release_client().append_release_decision(**request)

    def test_current_head_with_revoked_witness_is_denied(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        self.service.revoke_witness(new_checkpoint="c" * 64)
        request = self._release_request("7" * 32)
        with self.assertRaisesRegex(AnchorError, "conflicted"):
            self._release_client().append_release_decision(**request)
        self.assertEqual(getattr(self.service, "decision_log", []), [])

    def test_signed_but_incorrect_decision_digest_is_rejected(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        class WrongDigest:
            def append_release_decision(inner, **request):
                raw, _ = self.service.append_release_decision(**request)
                value = json.loads(raw)
                value["decision_sha256"] = "f" * 64
                raw = _canonical(value)
                with tempfile.TemporaryDirectory() as td:
                    body, sig = Path(td) / "body", Path(td) / "sig"
                    body.write_bytes(raw)
                    subprocess.run(["openssl", "dgst", "-sha256", "-sign",
                                    str(self.private), "-out", str(sig), str(body)],
                                   check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    return raw, sig.read_bytes()
        with self.assertRaisesRegex(AnchorError, "digest does not match"):
            self._release_client(WrongDigest()).append_release_decision(**self._release_request("1" * 32))


    def test_release_decision_idempotent_retry_returns_original_receipt(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        request = self._release_request("6" * 32)
        first = self._release_client().append_release_decision(**request)
        retry = self._release_client().append_release_decision(**request)
        self.assertEqual(first, retry)
        self.assertEqual(len(self.service.decision_log), 1)

    def test_release_operation_id_reuse_with_different_request_is_rejected(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        request = self._release_request("5" * 32)
        self._release_client().append_release_decision(**request)
        request["frozen_manifest_sha256"] = "d" * 64
        with self.assertRaisesRegex(AnchorError, "reused"):
            self._release_client().append_release_decision(**request)

    def test_release_receipt_tampering_is_rejected(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        class Tampered:
            def append_release_decision(inner, **request):
                raw, signature = self.service.append_release_decision(**request)
                value = json.loads(raw)
                value["frozen_manifest_sha256"] = "e" * 64
                return _canonical(value), signature
        with self.assertRaises(AnchorError):
            self._release_client(Tampered()).append_release_decision(**self._release_request("4" * 32))

    def test_timeout_after_commit_reconciles_by_retrying_same_operation_id(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        class LoseFirstResponse:
            def __init__(inner):
                inner.first = True
            def append_release_decision(inner, **request):
                response = self.service.append_release_decision(**request)
                if inner.first:
                    inner.first = False
                    raise TimeoutError("simulated lost response after server commit")
                return response
        client = self._release_client(LoseFirstResponse())
        request = self._release_request("3" * 32)
        with self.assertRaises(TimeoutError):
            client.append_release_decision(**request)
        receipt = client.append_release_decision(**request)
        self.assertEqual(receipt.operation_id, request["operation_id"])
        self.assertEqual(len(self.service.decision_log), 1)

    def test_concurrent_revocation_and_release_have_one_linearized_order(self):
        self.service.active_witnesses = {"witness-alpha": "b" * 64}
        request = self._release_request("2" * 32)
        barrier = threading.Barrier(2)
        outcomes = []
        def release():
            barrier.wait()
            try:
                result = self._release_client().append_release_decision(**request)
                outcomes.append(("release", result.status))
            except AnchorError:
                outcomes.append(("release", "CONFLICT"))
        def revoke():
            barrier.wait()
            self.service.revoke_witness(new_checkpoint="f" * 64)
            outcomes.append(("revoke", "COMMITTED"))
        threads = [threading.Thread(target=release), threading.Thread(target=revoke)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(outcomes), 2)
        if self.service.decision_log:
            self.assertEqual(self.service.decision_log[0]["revision"], 2)
            self.assertEqual(self.service.revision, 3)
        else:
            release_outcome = next(value for kind, value in outcomes if kind == "release")
            self.assertEqual(release_outcome, "CONFLICT")
            self.assertEqual(self.service.revision, 2)


if __name__ == "__main__":
    unittest.main()
