#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

from segmentation11_p1_external_monotonic_anchor import (
    AnchorConflict, AnchorError, ExternalMonotonicAnchorClient, ExternalReleaseDecisionClient,\n    RELEASE_DECISION_SCHEMA, SCHEMA, _canonical,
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


if __name__ == "__main__":
    unittest.main()
