#!/usr/bin/env python3
from __future__ import annotations

import multiprocessing
import subprocess
import tempfile
import unittest
from pathlib import Path

from segmentation11_p1_external_monotonic_anchor import (
    AnchorError, ExternalReleaseDecisionClient,
)
from segmentation11_p1_witness_trust_policy import public_key_fingerprint
from segmentation11_p2_durable_anchor_reference import DurableReferenceAnchor


def _release_worker(args, barrier, output):
    state, private, public, pin, checkpoint, operation_id = args
    service = DurableReferenceAnchor(Path(state), Path(private), anchor_id="p2-test")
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
        self.private = self.root / "private.pem"
        self.public = self.root / "public.pem"
        subprocess.run(
            ["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt",
             "rsa_keygen_bits:2048", "-out", str(self.private)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        subprocess.run(
            ["openssl", "pkey", "-in", str(self.private), "-pubout",
             "-out", str(self.public)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.pin = public_key_fingerprint(self.public)
        self.state = self.root / "anchor-state.json"
        self.service = DurableReferenceAnchor(
            self.state, self.private, anchor_id="p2-test")
        self.service.set_witness("witness-A", "b" * 64)
        self.client = ExternalReleaseDecisionClient(
            self.service, self.public, expected_signing_key_sha256=self.pin,
            expected_anchor_id="p2-test")

    def tearDown(self):
        self.temp.cleanup()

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
        restarted = DurableReferenceAnchor(
            self.state, self.private, anchor_id="p2-test")
        retry = ExternalReleaseDecisionClient(
            restarted, self.public, expected_signing_key_sha256=self.pin,
            expected_anchor_id="p2-test").append_release_decision(**request)
        self.assertEqual(first, retry)
        snapshot = restarted.snapshot_for_test()
        self.assertEqual(snapshot["revision"], 3)
        self.assertEqual(len(snapshot["decisions"]), 1)
        self.assertEqual(len(snapshot["operations"]), 1)

    def test_same_operation_id_with_different_request_is_rejected_after_restart(self):
        request = self._request("2" * 32)
        self.client.append_release_decision(**request)
        restarted = DurableReferenceAnchor(
            self.state, self.private, anchor_id="p2-test")
        request["run_id"] = "different-run"
        client = ExternalReleaseDecisionClient(
            restarted, self.public, expected_signing_key_sha256=self.pin,
            expected_anchor_id="p2-test")
        with self.assertRaisesRegex(AnchorError, "reused"):
            client.append_release_decision(**request)

    def test_revocation_first_denies_release_and_persists_conflict(self):
        request = self._request("3" * 32)
        self.service.revoke_witness("witness-A")
        restarted = DurableReferenceAnchor(
            self.state, self.private, anchor_id="p2-test")
        client = ExternalReleaseDecisionClient(
            restarted, self.public, expected_signing_key_sha256=self.pin,
            expected_anchor_id="p2-test")
        with self.assertRaisesRegex(AnchorError, "conflicted"):
            client.append_release_decision(**request)
        # The exact conflict is durable: retrying after restart cannot turn it into success.
        again = DurableReferenceAnchor(
            self.state, self.private, anchor_id="p2-test")
        client2 = ExternalReleaseDecisionClient(
            again, self.public, expected_signing_key_sha256=self.pin,
            expected_anchor_id="p2-test")
        with self.assertRaisesRegex(AnchorError, "conflicted"):
            client2.append_release_decision(**request)
        self.assertEqual(again.snapshot_for_test()["decisions"], [])

    def test_release_first_is_durable_before_later_revocation(self):
        receipt = self.client.append_release_decision(**self._request("4" * 32))
        self.assertEqual(receipt.status, "COMMITTED")
        self.service.revoke_witness("witness-A")
        snapshot = self.service.snapshot_for_test()
        self.assertEqual(snapshot["decisions"][0]["revision"], 3)
        self.assertEqual(snapshot["revision"], 4)
        self.assertNotIn("witness-A", snapshot["active_witnesses"])

    def test_noncanonical_or_tampered_state_fails_closed(self):
        original = self.state.read_bytes()
        self.state.write_bytes(original + b" ")
        with self.assertRaisesRegex(AnchorError, "not canonical"):
            DurableReferenceAnchor(self.state, self.private, anchor_id="p2-test")
        self.state.write_bytes(b"{")
        with self.assertRaisesRegex(AnchorError, "unreadable"):
            DurableReferenceAnchor(self.state, self.private, anchor_id="p2-test")

    def test_two_processes_with_different_ids_have_one_cas_winner(self):
        context = multiprocessing.get_context("fork")
        barrier = context.Barrier(2)
        output = context.Queue()
        args = [
            (str(self.state), str(self.private), str(self.public), self.pin, self.service.snapshot_for_test()["checkpoint_sha256"], "5" * 32),
            (str(self.state), str(self.private), str(self.public), self.pin, self.service.snapshot_for_test()["checkpoint_sha256"], "6" * 32),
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
