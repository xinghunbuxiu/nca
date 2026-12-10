import tempfile
import unittest
from pathlib import Path

from nca.knowledge_archive import KnowledgeArchive
from nca.learning_event_ledger import AppendOnlyLearningLedger
from nca.learning_provider_lifecycle import (
    ProviderLifecycleError, ProviderLifecycleEventWriter, ProviderOutcomeUnknown,
    execute_provider_learning_action, reconcile_provider_learning_action,
)
from nca.learning_provider_protocol import (
    ExternalLearningActionReceipt, ExternalLearningActionRequest,
    ProviderCapabilities, UsageMeasure, archive_provider_exchange,
)


class ProviderLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.archive = KnowledgeArchive(root / "archive")
        self.ledger = AppendOnlyLearningLedger(root / "events.jsonl")
        self.writer = ProviderLifecycleEventWriter(self.ledger, "test-worker")
        self.exchange = archive_provider_exchange(
            archive=self.archive, credential_free_request=True,
            request_bytes=b'{"query":"test"}', raw_response_bytes=b'{"items":[]}',
        )
        self.request = ExternalLearningActionRequest(
            "operation-1", "idempotency-1", "provider", "v1", "SEARCH",
            "learning.search", self.exchange.request_digest, self.exchange.request_digest,
            (UsageMeasure("requests", 1, "requests"),),
            "2026-12-10T10:00:00Z",
        )
        self.capabilities = ProviderCapabilities("provider", "v1", True, True, True, True)

    def tearDown(self):
        self.temp.cleanup()

    def receipt(self, status="SUCCEEDED"):
        return ExternalLearningActionReceipt(
            self.request.operation_id, self.request.idempotency_key,
            self.request.provider_id, self.request.provider_version,
            self.request.request_digest, status,
            "2026-12-10T10:00:01Z", "2026-12-10T10:00:02Z",
            (UsageMeasure("requests", 1, "requests"),) if status != "UNKNOWN" else (),
            self.exchange.response_digest if status == "SUCCEEDED" else None,
            "provider-request-1",
        )

    def test_start_is_persisted_before_provider_invocation(self):
        order = []
        def invoke(request):
            order.append(self.writer.inspect(operation_id=request.operation_id)["state"])
            return self.receipt()
        execute_provider_learning_action(
            request=self.request, capabilities=self.capabilities, invoke=invoke,
            archive=self.archive, event_writer=self.writer,
        )
        self.assertEqual(order, ["OUTCOME_UNKNOWN_REQUIRES_RECONCILIATION"])
        self.assertEqual(self.writer.inspect(operation_id="operation-1")["state"], "SUCCEEDED")

    def test_provider_exception_becomes_unknown_and_blocks_replay(self):
        def invoke(request):
            raise TimeoutError("network timeout")
        with self.assertRaises(ProviderOutcomeUnknown):
            execute_provider_learning_action(
                request=self.request, capabilities=self.capabilities, invoke=invoke,
                archive=self.archive, event_writer=self.writer,
            )
        self.assertEqual(self.writer.inspect(operation_id="operation-1")["state"], "UNKNOWN")
        with self.assertRaisesRegex(ProviderLifecycleError, "reconcile"):
            execute_provider_learning_action(
                request=self.request, capabilities=self.capabilities, invoke=lambda _: self.receipt(),
                archive=self.archive, event_writer=self.writer,
            )

    def test_unknown_receipt_requires_reconciliation(self):
        with self.assertRaises(ProviderOutcomeUnknown):
            execute_provider_learning_action(
                request=self.request, capabilities=self.capabilities,
                invoke=lambda _: self.receipt("UNKNOWN"),
                archive=self.archive, event_writer=self.writer,
            )
        self.assertEqual(self.writer.inspect(operation_id="operation-1")["state"], "UNKNOWN")

    def test_reconciliation_requires_matching_idempotency_key(self):
        with self.assertRaises(ProviderLifecycleError):
            reconcile_provider_learning_action(
                operation_id="operation-1", idempotency_key="wrong",
                provider_outcome="SUCCEEDED", provider_request_id="req-1",
                reconciliation_reference="ticket-1", event_writer=self.writer,
            )


    def test_reconciliation_rejects_wrong_idempotency_key_after_unknown(self):
        with self.assertRaises(ProviderOutcomeUnknown):
            execute_provider_learning_action(
                request=self.request, capabilities=self.capabilities,
                invoke=lambda _: self.receipt("UNKNOWN"),
                archive=self.archive, event_writer=self.writer,
            )
        with self.assertRaisesRegex(ProviderLifecycleError, "idempotency key"):
            reconcile_provider_learning_action(
                operation_id="operation-1", idempotency_key="wrong",
                provider_outcome="SUCCEEDED", provider_request_id="req-1",
                reconciliation_reference="ticket-1", event_writer=self.writer,
            )

    def test_reconciled_outcome_is_explicit_and_never_authorizes_replay(self):
        with self.assertRaises(ProviderOutcomeUnknown):
            execute_provider_learning_action(
                request=self.request, capabilities=self.capabilities,
                invoke=lambda _: self.receipt("UNKNOWN"),
                archive=self.archive, event_writer=self.writer,
            )
        result = reconcile_provider_learning_action(
            operation_id="operation-1", idempotency_key="idempotency-1",
            provider_outcome="SUCCEEDED", provider_request_id="provider-request-1",
            reconciliation_reference="provider-console-case-1", event_writer=self.writer,
        )
        self.assertEqual(result["state"], "RECONCILED")
        self.assertFalse(result["automatic_retry_authorized"])

    def test_success_requires_archived_raw_response(self):
        with self.assertRaises(ProviderOutcomeUnknown):
            execute_provider_learning_action(
                request=self.request, capabilities=self.capabilities,
                invoke=lambda _: ExternalLearningActionReceipt(
                    self.request.operation_id, self.request.idempotency_key,
                    self.request.provider_id, self.request.provider_version,
                    self.request.request_digest, "SUCCEEDED",
                    "2026-12-10T10:00:01Z", "2026-12-10T10:00:02Z",
                    (UsageMeasure("requests", 1, "requests"),),
                    "sha256:" + "f" * 64,
                ),
                archive=self.archive, event_writer=self.writer,
            )
        self.assertEqual(self.writer.inspect(operation_id="operation-1")["state"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
