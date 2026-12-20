import json
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

from generate_segmentation11_p1_fixtures import build as fixtures
from segmentation11_p1_package import build
from segmentation11_p1_intake import accept
from segmentation11_p1_run_lifecycle import (
    initialize_run, freeze_run, unseal_for_evaluator,
    unseal_for_evaluator_witness_legacy, unseal_for_evaluator_with_external_anchor,
    canonical_bytes, sha256,
)
from segmentation11_p1_audit_export import export
from segmentation11_p1_witness_receipt import create_receipt, public_key_fingerprint
from segmentation11_p1_witness_gate import record_witness_receipt, record_witness_receipt_legacy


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
        self.public_fingerprint = public_key_fingerprint(self.public)

    def tearDown(self):
        self.tmp.cleanup()

    def test_unsafe_run_id_rejected_before_path_resolution(self):
        with self.assertRaisesRegex(ValueError, "safe non-empty identifier"):
            record_witness_receipt_legacy("../outside", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)

    def test_strict_unseal_rejects_run_without_witness_event(self):
        with self.assertRaisesRegex(ValueError, "requires a verified witness"):
            unseal_for_evaluator_witness_legacy("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public, self.public_fingerprint)

    def test_verified_witness_event_is_mandatory_precondition(self):
        recorded = record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        self.assertEqual(recorded["event"]["event_type"], "WITNESS_RECEIPT_VERIFIED")
        event = unseal_for_evaluator_witness_legacy("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                     "evaluator", self.archive, self.receipt, self.signature, self.public, self.public_fingerprint)
        self.assertEqual(event["event_type"], "EVALUATOR_UNSEALED")

    def test_wrong_signature_cannot_record_witness_event(self):
        self.signature.write_bytes(self.signature.read_bytes() + b"x")
        with self.assertRaisesRegex(ValueError, "signature length"):
            record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual([e["event_type"] for e in _load_events(self.run)], ["RUN_OPENED", "RUN_FROZEN"])


    def test_archive_mutation_after_witness_record_blocks_unseal(self):
        record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        self.archive.write_bytes(self.archive.read_bytes() + b"tampered")
        with self.assertRaisesRegex(ValueError, "archive_sha256"):
            unseal_for_evaluator_witness_legacy("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public, self.public_fingerprint)

    def test_signature_mutation_after_witness_record_blocks_unseal(self):
        record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        self.signature.write_bytes(self.signature.read_bytes() + b"x")
        with self.assertRaisesRegex(ValueError, "signature length"):
            unseal_for_evaluator_witness_legacy("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public, self.public_fingerprint)

    def test_receipt_mutation_after_witness_record_blocks_unseal(self):
        record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        self.receipt.write_bytes(self.receipt.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "canonical"):
            unseal_for_evaluator_witness_legacy("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public, self.public_fingerprint)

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
            record_witness_receipt_legacy("gate-run", other_archive, other_receipt, other_signature,
                                   self.public, self.run_root, self.public_fingerprint)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual([e["event_type"] for e in _load_events(self.run)], ["RUN_OPENED", "RUN_FROZEN"])


    def test_rehashed_event_identity_tamper_is_detected_against_signed_receipt(self):
        record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        events_path = self.run / "events.jsonl"
        lines = events_path.read_bytes().splitlines()
        event = json.loads(lines[-1].decode("utf-8"))
        event["payload"]["witness_identity_asserted_in_signed_receipt"] = "forged-local-identity"
        core = {k: v for k, v in event.items() if k != "event_sha256"}
        event["event_sha256"] = sha256(canonical_bytes(core))
        lines[-1] = canonical_bytes(event)
        events_path.write_bytes(b"\n".join(lines) + b"\n")
        with self.assertRaisesRegex(ValueError, "differs from signed receipt"):
            unseal_for_evaluator_witness_legacy("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                                 "evaluator", self.archive, self.receipt, self.signature, self.public, self.public_fingerprint)


    def test_two_processes_racing_to_unseal_only_release_once(self):
        import multiprocessing
        from segmentation11_p1_run_lifecycle import _load_events
        record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        ctx = multiprocessing.get_context("fork")
        start = ctx.Event()
        results = ctx.Queue()
        args = {
            "repo_root": str(Path(__file__).resolve().parents[1] / "experiments"),
            "run_id": "gate-run",
            "manifest_sha256": self.frozen["manifest"]["manifest_sha256"],
            "run_root": str(self.run_root), "store": str(self.store),
            "identity": "parallel-evaluator", "archive": str(self.archive),
            "receipt": str(self.receipt), "signature": str(self.signature),
            "public": str(self.public),
            "expected_public_fingerprint": self.public_fingerprint,
        }
        workers = [ctx.Process(target=_strict_unseal_worker, args=(args, start, results)) for _ in range(2)]
        for worker in workers:
            worker.start()
        start.set()
        outcomes = [results.get(timeout=20) for _ in workers]
        for worker in workers:
            worker.join(20)
            self.assertEqual(worker.exitcode, 0)
        self.assertEqual(sum(1 for status, _ in outcomes if status == "success"), 1, outcomes)
        self.assertEqual(sum(1 for status, _ in outcomes if status == "rejected"), 1, outcomes)
        events = _load_events(self.run)
        self.assertEqual([e["event_type"] for e in events].count("EVALUATOR_UNSEALED"), 1)

    def test_crash_after_witness_event_fails_closed_with_stale_lock(self):
        from segmentation11_p1_run_lifecycle import _load_events, unseal_for_evaluator
        record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        lock = self.run / ".lifecycle.lock"
        lock.write_text('{"pid":-1,"purpose":"simulated-crash"}\\n', encoding="utf-8")
        before = [e["event_type"] for e in _load_events(self.run)]
        self.assertEqual(before, ["RUN_OPENED", "RUN_FROZEN", "WITNESS_RECEIPT_VERIFIED"])
        with self.assertRaisesRegex(ValueError, "lock is held or stale"):
            unseal_for_evaluator_witness_legacy("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root,
                                 self.store, "evaluator", self.archive, self.receipt, self.signature, self.public, self.public_fingerprint)
        self.assertTrue(lock.exists(), "stale lock must be preserved, never auto-cleared")
        self.assertEqual([e["event_type"] for e in _load_events(self.run)], before)

    def test_retry_after_unseal_event_does_not_issue_second_release(self):
        from segmentation11_p1_run_lifecycle import _load_events
        record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        kwargs = ("gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root, self.store,
                  "evaluator", self.archive, self.receipt, self.signature, self.public, self.public_fingerprint)
        first = unseal_for_evaluator_witness_legacy(*kwargs)
        self.assertEqual(first["event_type"], "EVALUATOR_UNSEALED")
        with self.assertRaisesRegex(ValueError, "verified witness receipt event"):
            unseal_for_evaluator_witness_legacy(*kwargs)
        events = _load_events(self.run)
        self.assertEqual([e["event_type"] for e in events].count("EVALUATOR_UNSEALED"), 1)

    def test_witness_event_is_single_use_and_replay_rejected(self):
        record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)
        with self.assertRaisesRegex(ValueError, "not-yet-unsealed"):
            record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature, self.public, self.run_root, self.public_fingerprint)


    def test_valid_signature_with_unpinned_or_wrong_key_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "independently pinned trust anchor"):
            record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature,
                                   self.public, self.run_root, "0" * 64)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual([e["event_type"] for e in _load_events(self.run)],
                         ["RUN_OPENED", "RUN_FROZEN"])

    def test_missing_trust_anchor_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "independently pinned lowercase SHA-256"):
            record_witness_receipt_legacy("gate-run", self.archive, self.receipt, self.signature,
                                   self.public, self.run_root)


    def test_final_unseal_rechecks_external_pin_not_only_recorded_event(self):
        policy_kwargs = self._signed_policy_kwargs()
        record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature,
            self.public, self.run_root, self.public_fingerprint, **policy_kwargs)
        with self.assertRaisesRegex(ValueError, "independently pinned trust anchor"):
            unseal_for_evaluator(
                "gate-run", self.frozen["manifest"]["manifest_sha256"],
                self.run_root, self.store, "evaluator", self.archive,
                self.receipt, self.signature, self.public, "0" * 64, **policy_kwargs)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual([e["event_type"] for e in _load_events(self.run)],
                         ["RUN_OPENED", "RUN_FROZEN", "WITNESS_RECEIPT_VERIFIED"])

    def test_formal_record_api_cannot_omit_trust_policy(self):
        with self.assertRaises(TypeError):
            record_witness_receipt(
                "gate-run", self.archive, self.receipt, self.signature,
                self.public, self.run_root, self.public_fingerprint)

    def test_formal_record_api_cannot_omit_monotonic_checkpoint(self):
        kwargs = self._signed_policy_kwargs()
        kwargs.pop("policy_checkpoint_database")
        kwargs.pop("expected_policy_checkpoint_sha256")
        with self.assertRaises(TypeError):
            record_witness_receipt(
                "gate-run", self.archive, self.receipt, self.signature,
                self.public, self.run_root, self.public_fingerprint, **kwargs)

    def test_formal_unseal_api_cannot_omit_monotonic_checkpoint(self):
        kwargs = self._signed_policy_kwargs()
        record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature,
            self.public, self.run_root, self.public_fingerprint, **kwargs)
        kwargs.pop("policy_checkpoint_database")
        kwargs.pop("expected_policy_checkpoint_sha256")
        with self.assertRaises(TypeError):
            unseal_for_evaluator(
                "gate-run", self.frozen["manifest"]["manifest_sha256"],
                self.run_root, self.store, "evaluator", self.archive,
                self.receipt, self.signature, self.public, self.public_fingerprint,
                **kwargs)

    def test_formal_unseal_api_cannot_omit_trust_policy(self):
        record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature,
            self.public, self.run_root, self.public_fingerprint, **self._signed_policy_kwargs())
        with self.assertRaises(TypeError):
            unseal_for_evaluator(
                "gate-run", self.frozen["manifest"]["manifest_sha256"],
                self.run_root, self.store, "evaluator", self.archive,
                self.receipt, self.signature, self.public, self.public_fingerprint)

    def _external_anchor_client(self, policy_kwargs):
        from test_segmentation11_p1_external_monotonic_anchor import FakeAnchorService
        from segmentation11_p1_external_monotonic_anchor import ExternalReleaseDecisionClient
        from segmentation11_p1_witness_trust_policy import public_key_fingerprint

        anchor_private = self.root / "external-anchor-private.pem"
        anchor_public = self.root / "external-anchor-public.pem"
        subprocess.run(
            ["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt",
             "rsa_keygen_bits:2048", "-out", str(anchor_private)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        subprocess.run(
            ["openssl", "pkey", "-in", str(anchor_private), "-pubout",
             "-out", str(anchor_public)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        service = FakeAnchorService(anchor_private)
        service.sequence = policy_kwargs["expected_trust_policy_sequence"]
        service.checkpoint = policy_kwargs["expected_policy_checkpoint_sha256"]
        service.active_witnesses = {"witness-gate-test": self.public_fingerprint}
        anchor_pin = public_key_fingerprint(anchor_public)
        client = ExternalReleaseDecisionClient(
            service, anchor_public,
            expected_signing_key_sha256=anchor_pin,
            expected_anchor_id="test-anchor",
        )
        return service, client

    def _external_unseal(self, policy_kwargs, client, operation_id="a" * 32):
        return unseal_for_evaluator_with_external_anchor(
            "gate-run", self.frozen["manifest"]["manifest_sha256"],
            self.run_root, self.store, "external-evaluator",
            self.archive, self.receipt, self.signature, self.public,
            self.public_fingerprint,
            external_release_decision_client=client,
            expected_external_anchor_revision=1,
            external_release_operation_id=operation_id,
            **policy_kwargs,
        )

    def test_external_atomic_release_receipt_is_bound_to_unseal_event(self):
        policy_kwargs = self._signed_policy_kwargs()
        record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature,
            self.public, self.run_root, self.public_fingerprint, **policy_kwargs,
        )
        service, client = self._external_anchor_client(policy_kwargs)
        event = self._external_unseal(policy_kwargs, client)
        decision = event["payload"]["external_release_decision"]
        self.assertEqual(event["event_type"], "EVALUATOR_UNSEALED")
        self.assertEqual(decision["status"], "COMMITTED")
        self.assertEqual(decision["revision"], 2)
        self.assertEqual(decision["policy_sequence"], 1)
        self.assertEqual(decision["run_id"], "gate-run")
        self.assertEqual(
            decision["frozen_manifest_sha256"],
            self.frozen["manifest"]["manifest_sha256"],
        )
        self.assertEqual(decision["witness_identity"], "witness-gate-test")
        self.assertEqual(decision["witness_key_sha256"], self.public_fingerprint)
        self.assertEqual(decision["decision_type"], "EVALUATOR_KEY_RELEASE")
        self.assertEqual(len(decision["receipt_sha256"]), 64)
        self.assertEqual(len(decision["signature_sha256"]), 64)
        self.assertEqual(len(service.decision_log), 1)
        self.assertEqual(service.revision, 2)

    def test_revocation_committed_first_denies_external_unseal(self):
        policy_kwargs = self._signed_policy_kwargs()
        record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature,
            self.public, self.run_root, self.public_fingerprint, **policy_kwargs,
        )
        service, client = self._external_anchor_client(policy_kwargs)
        service.revoke_witness(new_checkpoint="f" * 64)
        with self.assertRaisesRegex(ValueError, "conflicted"):
            self._external_unseal(policy_kwargs, client)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual(
            [event["event_type"] for event in _load_events(self.run)],
            ["RUN_OPENED", "RUN_FROZEN", "WITNESS_RECEIPT_VERIFIED"],
        )
        self.assertEqual(service.decision_log, [])

    def test_local_frozen_input_failure_prevents_remote_release_request(self):
        policy_kwargs = self._signed_policy_kwargs()
        record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature,
            self.public, self.run_root, self.public_fingerprint, **policy_kwargs,
        )
        service, client = self._external_anchor_client(policy_kwargs)
        (self.store / "candidate-gate" / "submission.json").write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "changed after freeze"):
            self._external_unseal(policy_kwargs, client)
        self.assertEqual(service.decision_log, [])
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertNotIn("EVALUATOR_UNSEALED", [e["event_type"] for e in _load_events(self.run)])

    def test_lost_remote_response_retries_same_operation_before_unseal(self):
        policy_kwargs = self._signed_policy_kwargs()
        record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature,
            self.public, self.run_root, self.public_fingerprint, **policy_kwargs,
        )
        service, client = self._external_anchor_client(policy_kwargs)

        class LoseFirstResponse:
            def __init__(self):
                self.first = True

            def append_release_decision(self, **request):
                response = service.append_release_decision(**request)
                if self.first:
                    self.first = False
                    raise TimeoutError("simulated lost response after remote commit")
                return response

        retry_client = type(client)(
            client.transport, client.signing_public_key,
            expected_signing_key_sha256=client.transport_pin,
            expected_anchor_id="test-anchor",
        ) if False else None
        # Rebuild the client around a response-losing transport while retaining
        # the same independently pinned public key.
        from segmentation11_p1_external_monotonic_anchor import ExternalReleaseDecisionClient
        from segmentation11_p1_witness_trust_policy import public_key_fingerprint
        anchor_public = self.root / "external-anchor-public.pem"
        anchor_pin = public_key_fingerprint(anchor_public)
        losing_client = ExternalReleaseDecisionClient(
            LoseFirstResponse(), anchor_public,
            expected_signing_key_sha256=anchor_pin,
            expected_anchor_id="test-anchor",
        )
        operation_id = "b" * 32
        with self.assertRaisesRegex(TimeoutError, "lost response"):
            self._external_unseal(policy_kwargs, losing_client, operation_id)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertNotIn("EVALUATOR_UNSEALED", [e["event_type"] for e in _load_events(self.run)])
        self.assertEqual(len(service.decision_log), 1)

        # The exact same operation ID and request recover the original receipt.
        event = self._external_unseal(policy_kwargs, client, operation_id)
        self.assertEqual(event["event_type"], "EVALUATOR_UNSEALED")
        self.assertEqual(event["payload"]["external_release_decision"]["operation_id"], operation_id)
        self.assertEqual(len(service.decision_log), 1)


    def _signed_policy_kwargs(self, status="ACTIVE", sequence=1):
        from segmentation11_p1_witness_trust_policy import _canonical, _sha, public_key_fingerprint
        from segmentation11_p1_monotonic_policy_store import MonotonicPolicyStore
        root_private, root_public = self.root / "trust-root-private.pem", self.root / "trust-root-public.pem"
        if not root_private.exists():
            subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt",
                            "rsa_keygen_bits:2048", "-out", str(root_private)],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            subprocess.run(["openssl", "pkey", "-in", str(root_private), "-pubout",
                            "-out", str(root_public)], check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        policy_path, signature_path = self.root / "trust-policy.json", self.root / "trust-policy.sig"
        unsigned = self.root / "trust-policy-unsigned.json"

        def write_signed_policy(policy_status, policy_sequence):
            policy = {"schema": "NCA-SEG11-P1-WITNESS-TRUST-POLICY-01",
                      "generation": 1, "sequence": policy_sequence,
                      "witnesses": [{"identity": "witness-gate-test",
                                     "public_key_sha256": self.public_fingerprint,
                                     "status": policy_status}]}
            raw = _canonical(policy) + b"\n"
            policy_path.write_bytes(raw)
            unsigned.write_bytes(raw)
            subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(root_private),
                            "-out", str(signature_path), str(unsigned)],
                           check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            return raw

        database = self.root / "monotonic-policy.sqlite3"
        policy_store = MonotonicPolicyStore(database)
        root_fingerprint = public_key_fingerprint(root_public)
        if not database.exists():
            if sequence == 1:
                raw = write_signed_policy(status, 1)
                initialized = policy_store.initialize(
                    policy_path, signature_path, root_public,
                    expected_root_public_key_sha256=root_fingerprint,
                    expected_policy_sha256=_sha(raw),
                    expected_generation=1, expected_sequence=1)
                checkpoint = initialized["checkpoint_sha256"]
                self._policy_checkpoint_sha256 = checkpoint
            else:
                bootstrap = write_signed_policy("ACTIVE", 1)
                initialized = policy_store.initialize(
                    policy_path, signature_path, root_public,
                    expected_root_public_key_sha256=root_fingerprint,
                    expected_policy_sha256=_sha(bootstrap),
                    expected_generation=1, expected_sequence=1)
                current = policy_store.read(
                    expected_checkpoint_sha256=initialized["checkpoint_sha256"])
                raw = write_signed_policy(status, sequence)
                advanced = policy_store.advance(
                    policy_path, signature_path, root_public,
                    expected_root_public_key_sha256=root_fingerprint,
                    expected_policy_sha256=_sha(raw), expected_generation=1,
                    expected_sequence=2, expected_current_sequence=1,
                    expected_current_policy_sha256=current["policy_sha256"],
                    expected_checkpoint_sha256=current["checkpoint_sha256"])
                checkpoint = advanced["checkpoint_sha256"]
                self._policy_checkpoint_sha256 = checkpoint
        else:
            current = policy_store.read(
                expected_checkpoint_sha256=self._policy_checkpoint_sha256)
            raw = write_signed_policy(status, sequence)
            if sequence == 1 and current["sequence"] == 1:
                if current["policy_sha256"] != _sha(raw):
                    raise AssertionError("cannot replace an initialized sequence-1 policy")
                checkpoint = current["checkpoint_sha256"]
            elif sequence == 2 and current["sequence"] == 1:
                advanced = policy_store.advance(
                    policy_path, signature_path, root_public,
                    expected_root_public_key_sha256=root_fingerprint,
                    expected_policy_sha256=_sha(raw), expected_generation=1,
                    expected_sequence=2, expected_current_sequence=1,
                    expected_current_policy_sha256=current["policy_sha256"],
                    expected_checkpoint_sha256=current["checkpoint_sha256"])
                checkpoint = advanced["checkpoint_sha256"]
            elif sequence == 2 and current["sequence"] == 2:
                if current["policy_sha256"] != _sha(raw):
                    raise AssertionError("cannot replace an initialized sequence-2 policy")
                checkpoint = current["checkpoint_sha256"]
            else:
                raise AssertionError("unexpected policy checkpoint sequence")
            self._policy_checkpoint_sha256 = checkpoint

        return {
            "trust_policy_path": policy_path,
            "trust_policy_signature_path": signature_path,
            "trust_root_public_key": root_public,
            "expected_trust_root_public_key_sha256": root_fingerprint,
            "expected_trust_policy_sha256": _sha(raw),
            "expected_trust_policy_generation": 1,
            "expected_trust_policy_sequence": sequence,
            "policy_checkpoint_database": database,
            "expected_policy_checkpoint_sha256": checkpoint,
        }

    def test_signed_trust_policy_is_recorded_and_rechecked_at_unseal(self):
        policy_kwargs = self._signed_policy_kwargs()
        recorded = record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature, self.public,
            self.run_root, self.public_fingerprint, **policy_kwargs)
        payload = recorded["event"]["payload"]
        self.assertEqual(payload["authorization"], "ACTIVE_WITNESS_TRUST_POLICY_MATCH")
        self.assertEqual(payload["trust_policy_sequence"], 1)
        event = unseal_for_evaluator(
            "gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root,
            self.store, "evaluator", self.archive, self.receipt, self.signature,
            self.public, self.public_fingerprint, **policy_kwargs)
        self.assertEqual(event["event_type"], "EVALUATOR_UNSEALED")

    def test_revocation_after_record_blocks_new_evaluator_release(self):
        active_kwargs = self._signed_policy_kwargs("ACTIVE", 1)
        record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature, self.public,
            self.run_root, self.public_fingerprint, **active_kwargs)
        revoked_kwargs = self._signed_policy_kwargs("REVOKED", 2)
        with self.assertRaisesRegex(ValueError, "revoked witness key"):
            unseal_for_evaluator(
                "gate-run", self.frozen["manifest"]["manifest_sha256"], self.run_root,
                self.store, "evaluator", self.archive, self.receipt, self.signature,
                self.public, self.public_fingerprint, **revoked_kwargs)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual([e["event_type"] for e in _load_events(self.run)],
                         ["RUN_OPENED", "RUN_FROZEN", "WITNESS_RECEIPT_VERIFIED"])

    def test_revoked_policy_cannot_be_recorded(self):
        revoked_kwargs = self._signed_policy_kwargs("REVOKED", 2)
        with self.assertRaisesRegex(ValueError, "revoked witness key"):
            record_witness_receipt(
                "gate-run", self.archive, self.receipt, self.signature, self.public,
                self.run_root, self.public_fingerprint, **revoked_kwargs)
        from segmentation11_p1_run_lifecycle import _load_events
        self.assertEqual([e["event_type"] for e in _load_events(self.run)],
                         ["RUN_OPENED", "RUN_FROZEN"])


    def test_policy_revocation_advance_waits_until_formal_unseal_lease_finishes(self):
        from unittest.mock import patch
        import segmentation11_p1_run_lifecycle as lifecycle
        from segmentation11_p1_monotonic_policy_store import MonotonicPolicyStore
        from segmentation11_p1_witness_trust_policy import _canonical, _sha

        policy_kwargs = self._signed_policy_kwargs("ACTIVE", 1)
        record_witness_receipt(
            "gate-run", self.archive, self.receipt, self.signature, self.public,
            self.run_root, self.public_fingerprint, **policy_kwargs)

        candidate_path = self.root / "revoked-policy.json"
        candidate_unsigned = self.root / "revoked-policy-unsigned.json"
        candidate_signature = self.root / "revoked-policy.sig"
        candidate_raw = _canonical({
            "schema": "NCA-SEG11-P1-WITNESS-TRUST-POLICY-01",
            "generation": 1, "sequence": 2,
            "witnesses": [{"identity": "witness-gate-test",
                           "public_key_sha256": self.public_fingerprint,
                           "status": "REVOKED"}],
        }) + b"\n"
        candidate_path.write_bytes(candidate_raw)
        candidate_unsigned.write_bytes(candidate_raw)
        subprocess.run([
            "openssl", "dgst", "-sha256", "-sign",
            str(self.root / "trust-root-private.pem"),
            "-out", str(candidate_signature), str(candidate_unsigned)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        policy_store = MonotonicPolicyStore(policy_kwargs["policy_checkpoint_database"])
        current = policy_store.read(
            expected_checkpoint_sha256=policy_kwargs["expected_policy_checkpoint_sha256"])
        entered = threading.Event()
        release = threading.Event()
        advance_started = threading.Event()
        advance_done = threading.Event()
        outcomes = {}
        original = lifecycle._unseal_after_freeze_locked

        def blocked_unseal(*args, **kwargs):
            entered.set()
            if not release.wait(10):
                raise RuntimeError("test release gate timed out")
            return original(*args, **kwargs)

        def do_unseal():
            try:
                outcomes["unseal"] = unseal_for_evaluator(
                    "gate-run", self.frozen["manifest"]["manifest_sha256"],
                    self.run_root, self.store, "evaluator", self.archive,
                    self.receipt, self.signature, self.public,
                    self.public_fingerprint, **policy_kwargs)
            except Exception as exc:
                outcomes["unseal_error"] = repr(exc)

        def do_revocation():
            advance_started.set()
            try:
                outcomes["advance"] = policy_store.advance(
                    candidate_path, candidate_signature,
                    policy_kwargs["trust_root_public_key"],
                    expected_root_public_key_sha256=policy_kwargs["expected_trust_root_public_key_sha256"],
                    expected_policy_sha256=_sha(candidate_raw),
                    expected_generation=1, expected_sequence=2,
                    expected_current_sequence=current["sequence"],
                    expected_current_policy_sha256=current["policy_sha256"],
                    expected_checkpoint_sha256=current["checkpoint_sha256"])
            except Exception as exc:
                outcomes["advance_error"] = repr(exc)
            finally:
                advance_done.set()

        with patch.object(lifecycle, "_unseal_after_freeze_locked", blocked_unseal):
            unseal_thread = threading.Thread(target=do_unseal)
            unseal_thread.start()
            self.assertTrue(entered.wait(10), "unseal did not enter its decision critical section")
            advance_thread = threading.Thread(target=do_revocation)
            advance_thread.start()
            self.assertTrue(advance_started.wait(2))
            self.assertFalse(advance_done.wait(0.35),
                             "policy revocation advanced while evaluator unseal held its lease")
            release.set()
            unseal_thread.join(20)
            advance_thread.join(20)

        self.assertFalse(unseal_thread.is_alive())
        self.assertFalse(advance_thread.is_alive())
        self.assertIn("unseal", outcomes, outcomes)
        self.assertEqual(outcomes["unseal"]["event_type"], "EVALUATOR_UNSEALED")
        self.assertIn("advance", outcomes, outcomes)
        self.assertEqual(outcomes["advance"]["sequence"], 2)


def _strict_unseal_worker(args, start_event, result_queue):
    import sys
    sys.path.insert(0, str(args["repo_root"]))
    from segmentation11_p1_run_lifecycle import unseal_for_evaluator_witness_legacy
    start_event.wait(10)
    try:
        event = unseal_for_evaluator_witness_legacy(
            args["run_id"], args["manifest_sha256"], Path(args["run_root"]),
            Path(args["store"]), args["identity"], Path(args["archive"]),
            Path(args["receipt"]), Path(args["signature"]), Path(args["public"]),
            args["expected_public_fingerprint"],
        )
        result_queue.put(("success", event["event_type"]))
    except Exception as exc:
        result_queue.put(("rejected", str(exc)))


if __name__ == "__main__":
    unittest.main()
