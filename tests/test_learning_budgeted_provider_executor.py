import tempfile
import unittest
from pathlib import Path

from nca.knowledge_archive import KnowledgeArchive
from nca.learning_event_ledger import AppendOnlyLearningLedger
from nca.learning_provider_protocol import (
    ExternalLearningActionReceipt, ExternalLearningActionRequest,
    ProviderCapabilities, UsageMeasure, archive_provider_exchange,
)
from nca.learning_provider_lifecycle import (
    ProviderLifecycleEventWriter, ProviderOutcomeUnknown,
)
from nca.learning_usage_budget import UsageLimit
from nca.learning_usage_budget_persistence import PersistentLearningUsageBudget
from nca.learning_budgeted_provider_executor import (
    BudgetedProviderExecutionError, execute_budgeted_provider_learning_action,
)


class BudgetedProviderExecutorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.archive = KnowledgeArchive(root / "archive")
        self.ledger = AppendOnlyLearningLedger(root / "events.jsonl")
        self.writer = ProviderLifecycleEventWriter(self.ledger, "test-worker")
        self.exchange = archive_provider_exchange(
            archive=self.archive, credential_free_request=True,
            request_bytes=b'{"query":"water cycle"}',
            raw_response_bytes=b'{"results":[]}',
        )
        self.request = ExternalLearningActionRequest(
            "operation-1", "idempotency-1", "provider", "v1", "SEARCH",
            "learning.search", self.exchange.request_digest,
            self.exchange.request_digest,
            (UsageMeasure("requests", 1, "requests"),
             UsageMeasure("tokens", 800, "tokens")),
            "2026-12-10T10:00:00Z",
        )
        self.capabilities = ProviderCapabilities("provider", "v1", True, True, True, True)
        self.budget = PersistentLearningUsageBudget.open(
            budget_id="session-1", actor="test",
            limits=(UsageLimit("requests", "requests", 3),
                    UsageLimit("tokens", "tokens", 2000)),
            event_ledger=self.ledger,
        )

    def receipt(self, status="SUCCEEDED"):
        return ExternalLearningActionReceipt(
            self.request.operation_id, self.request.idempotency_key,
            self.request.provider_id, self.request.provider_version,
            self.request.request_digest, status,
            "2026-12-10T10:00:01Z", "2026-12-10T10:00:02Z",
            (UsageMeasure("requests", 1, "requests"),
             UsageMeasure("tokens", 500, "tokens")) if status != "UNKNOWN" else (),
            self.exchange.response_digest if status == "SUCCEEDED" else None,
            "provider-request-1",
        )

    def execute(self, invoke, permissions=("learning.search",), budget=None, writer=None):
        return execute_budgeted_provider_learning_action(
            request=self.request, capabilities=self.capabilities,
            available_permissions=permissions, invoke=invoke,
            archive=self.archive, event_writer=writer or self.writer,
            budget=budget or self.budget,
        )

    def test_reserves_before_invocation_and_settles_actual_usage(self):
        seen = []
        def invoke(request):
            events = self.ledger.read_events()
            seen.extend(e["event_type"] for e in events)
            return self.receipt()
        result = self.execute(invoke)
        self.assertLess(seen.index("LEARNING_USAGE_BUDGET_RESERVED"),
                        seen.index("EXTERNAL_LEARNING_ACTION_STARTED"))
        self.assertEqual(result.remaining_budget[("requests", "requests")], 2)
        self.assertEqual(result.remaining_budget[("tokens", "tokens")], 1500)
        reopened = PersistentLearningUsageBudget.open(
            budget_id="session-1", actor="test",
            limits=self.budget.projection.limits, event_ledger=self.ledger)
        self.assertEqual(reopened.projection.reservations[0].state, "SETTLED")

    def test_unknown_outcome_retains_full_reservation(self):
        with self.assertRaises(ProviderOutcomeUnknown):
            self.execute(lambda request: self.receipt("UNKNOWN"))
        reopened = PersistentLearningUsageBudget.open(
            budget_id="session-1", actor="test",
            limits=self.budget.projection.limits, event_ledger=self.ledger)
        self.assertEqual(reopened.projection.reservations[0].state, "UNKNOWN")
        self.assertEqual(reopened.projection.remaining()[("tokens", "tokens")], 1200)

    def test_provider_exception_retains_reservation_for_reconciliation(self):
        def invoke(request):
            raise TimeoutError("network timeout")
        with self.assertRaises(ProviderOutcomeUnknown):
            self.execute(invoke)
        self.assertEqual(self.budget.projection.reservations[0].state, "UNKNOWN")

    def test_permission_failure_does_not_reserve_or_invoke(self):
        invoked = []
        with self.assertRaises(BudgetedProviderExecutionError):
            self.execute(lambda request: invoked.append(request), permissions=())
        self.assertEqual(invoked, [])
        self.assertEqual(self.budget.projection.reservations, ())

    def test_budget_and_lifecycle_must_share_one_ledger(self):
        other = AppendOnlyLearningLedger(Path(self.temp.name) / "other.jsonl")
        other_writer = ProviderLifecycleEventWriter(other, "test-worker")
        with self.assertRaisesRegex(BudgetedProviderExecutionError, "share one event ledger"):
            self.execute(lambda request: self.receipt(), writer=other_writer)


if __name__ == "__main__":
    unittest.main()
