import tempfile
from dataclasses import replace
import unittest
from pathlib import Path

from nca.knowledge_archive import KnowledgeArchive
from nca.learning_action_selection import LearningActionOption
from nca.learning_event_ledger import AppendOnlyLearningLedger
from nca.learning_provider_protocol import (
    ExternalLearningActionReceipt, ExternalLearningActionRequest,
    ProviderCapabilities, UsageMeasure, archive_provider_exchange,
)
from nca.learning_provider_lifecycle import ProviderLifecycleEventWriter, ProviderOutcomeUnknown
from nca.learning_usage_budget import UsageLimit
from nca.learning_usage_budget_persistence import PersistentLearningUsageBudget
from nca.learning_provider_action_executor import (
    ProviderLearningArtifacts, build_budgeted_provider_action_executor,
)


class ProviderActionExecutorTests(unittest.TestCase):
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
            raw_response_bytes=b'{"items":[{"text":"raw result"}]}',
        )
        self.capabilities = ProviderCapabilities("search-provider", "v1", True, True, True, True)
        self.budget = PersistentLearningUsageBudget.open(
            budget_id="cycle-1", actor="test-worker",
            limits=(UsageLimit("requests", "requests", 4), UsageLimit("tokens", "tokens", 3000)),
            event_ledger=self.ledger,
        )
        self.option = LearningActionOption(
            action_id="search-water-cycle", covers_gap_ids=("criterion-water-cycle",),
            produces_artifact_types=("source_document",), cost=2,
            required_permissions=("learning.search",), fingerprint="search-water-cycle:v1",
        )
        self.questions = ("question-water-cycle",)
        self.request = ExternalLearningActionRequest(
            operation_id="cycle-1:search-water-cycle", idempotency_key="idem-cycle-1-search",
            provider_id="search-provider", provider_version="v1", operation_kind="SEARCH",
            required_permission="learning.search", request_digest=self.exchange.request_digest,
            request_archive_digest=self.exchange.request_digest,
            maximum_billable_usage=(UsageMeasure("requests", 1, "requests"),
                                    UsageMeasure("tokens", 1000, "tokens")),
            created_at="2026-12-10T10:00:00Z",
        )

    def build_executor(self, status="SUCCEEDED", request=None,
                       available_permissions=("learning.search",),
                       artifact_types=("source_document",), projector=None,
                       extractor=None, invoke_callback=None):
        def build_request(option, questions, archive):
            self.assertEqual(option.action_id, self.option.action_id)
            self.assertEqual(questions, self.questions)
            return self.request if request is None else request

        def invoke(request):
            if invoke_callback is not None:
                invoke_callback(request)
            usage = () if status == "UNKNOWN" else (
                UsageMeasure("requests", 1, "requests"),
                UsageMeasure("tokens", 400, "tokens"),
            )
            return ExternalLearningActionReceipt(
                operation_id=request.operation_id, idempotency_key=request.idempotency_key,
                provider_id=request.provider_id, provider_version=request.provider_version,
                request_digest=request.request_digest, status=status,
                started_at="2026-12-10T10:00:01Z", finished_at="2026-12-10T10:00:02Z",
                actual_usage=usage,
                response_archive_digest=self.exchange.response_digest if status == "SUCCEEDED" else None,
                provider_request_id="provider-request-1",
            )

        def extract(option, questions, request, receipt, archive):
            if extractor is not None:
                return extractor(option, questions, request, receipt, archive)
            self.assertEqual(archive.get_object(receipt.response_archive_digest),
                             b'{"items":[{"text":"raw result"}]}')
            return ProviderLearningArtifacts(
                artifact_types=artifact_types,
                evidence_candidates=({
                    "evidence_id": "evidence-water-cycle-1",
                    "criterion_id": "criterion-water-cycle",
                    "provenance_root": "source-root-water-cycle",
                    "claim": {"text": "raw result"},
                },),
            )

        return build_budgeted_provider_action_executor(
            capabilities=self.capabilities, available_permissions=available_permissions,
            invoke=invoke, build_request=build_request, extract_artifacts=extract,
            project_controller_cost=projector or (lambda option, receipt: 3),
            archive=self.archive, event_writer=self.writer, budget=self.budget,
        )

    def test_successful_provider_action_becomes_controller_execution(self):
        result = self.build_executor()(self.option, self.questions)
        self.assertEqual(result.observed.action_id, self.option.action_id)
        self.assertEqual(result.observed.execution_status, "SUCCEEDED")
        self.assertEqual(result.observed.actual_cost, 3)
        self.assertEqual(result.observed.actual_artifact_types, ("source_document",))
        self.assertEqual(result.observed.evidence_ids, ("evidence-water-cycle-1",))
        self.assertEqual(result.evidence_candidates[0]["criterion_id"], "criterion-water-cycle")
        self.assertEqual(self.budget.projection.reservations[0].state, "SETTLED")

    def test_failed_provider_action_has_no_evidence_candidates(self):
        result = self.build_executor("FAILED")(self.option, self.questions)
        self.assertEqual(result.observed.execution_status, "FAILED")
        self.assertEqual(result.observed.actual_artifact_types, ())
        self.assertEqual(result.evidence_candidates, ())
        self.assertEqual(self.budget.projection.reservations[0].state, "SETTLED")

    def test_unknown_provider_outcome_never_returns_controller_execution(self):
        with self.assertRaises(ProviderOutcomeUnknown):
            self.build_executor("UNKNOWN")(self.option, self.questions)
        self.assertEqual(self.budget.projection.reservations[0].state, "UNKNOWN")

    def test_provider_permission_must_be_declared_by_selected_action(self):
        request = replace(self.request, required_permission="learning.admin")
        executor = self.build_executor(
            request=request,
            available_permissions=("learning.search", "learning.admin"),
        )
        with self.assertRaisesRegex(ValueError, "not declared by the selected learning action"):
            executor(self.option, self.questions)

    def test_provider_artifact_types_must_be_declared_by_selected_action(self):
        executor = self.build_executor(artifact_types=("source_document", "unlisted_artifact"))
        with self.assertRaisesRegex(ValueError, "not declared by the selected learning action"):
            executor(self.option, self.questions)

    def test_cost_projection_failure_can_resume_without_provider_replay(self):
        calls = []
        projection_attempts = []
        def project(option, receipt):
            projection_attempts.append(receipt.operation_id)
            if len(projection_attempts) == 1:
                raise RuntimeError("temporary projection failure")
            return 3

        executor = self.build_executor(
            projector=project,
            invoke_callback=lambda request: calls.append(request.operation_id),
        )
        with self.assertRaisesRegex(RuntimeError, "temporary projection failure"):
            executor(self.option, self.questions)
        result = executor(self.option, self.questions)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result.observed.execution_status, "SUCCEEDED")
        self.assertEqual(result.observed.evidence_ids, ("evidence-water-cycle-1",))

    def test_artifact_extraction_failure_can_resume_without_provider_replay(self):
        calls = []
        extraction_attempts = []
        def extract(option, questions, request, receipt, archive):
            extraction_attempts.append(receipt.operation_id)
            if len(extraction_attempts) == 1:
                raise RuntimeError("temporary extraction failure")
            return ProviderLearningArtifacts(
                artifact_types=("source_document",),
                evidence_candidates=({
                    "evidence_id": "evidence-water-cycle-1",
                    "criterion_id": "criterion-water-cycle",
                    "provenance_root": "source-root-water-cycle",
                    "claim": {"text": "raw result"},
                },),
            )

        executor = self.build_executor(
            extractor=extract,
            invoke_callback=lambda request: calls.append(request.operation_id),
        )
        with self.assertRaisesRegex(RuntimeError, "temporary extraction failure"):
            executor(self.option, self.questions)
        result = executor(self.option, self.questions)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result.evidence_candidates[0]["evidence_id"], "evidence-water-cycle-1")

    def test_budget_settlement_failure_recovers_from_provider_receipt(self):
        calls = []
        executor = self.build_executor(
            invoke_callback=lambda request: calls.append(request.operation_id),
        )
        original_settle = self.budget.settle
        attempts = []
        def fail_once(*, operation_id, actual_usage):
            attempts.append(operation_id)
            if len(attempts) == 1:
                raise RuntimeError("temporary budget ledger write failure")
            return original_settle(operation_id=operation_id, actual_usage=actual_usage)

        self.budget.settle = fail_once
        with self.assertRaisesRegex(RuntimeError, "temporary budget ledger write failure"):
            executor(self.option, self.questions)
        result = executor(self.option, self.questions)
        self.assertEqual(len(calls), 1)
        self.assertEqual(self.budget.projection.reservations[0].state, "SETTLED")
        self.assertEqual(result.observed.execution_status, "SUCCEEDED")

    def test_controller_cost_is_separate_from_provider_usage(self):
        result = self.build_executor()(self.option, self.questions)
        self.assertEqual(result.observed.actual_cost, 3)
        self.assertEqual(self.budget.projection.remaining()[("tokens", "tokens")], 2600)


if __name__ == "__main__":
    unittest.main()
